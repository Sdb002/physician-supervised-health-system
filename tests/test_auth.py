"""Auth + roles: doctor approval flow, route protection, patient report scope,
signing in with a phone number, and getting back into an account."""

NO_AUTH = {"Authorization": ""}

DOCTOR_REG = {
    "name": "Dr Nadia Islam",
    "email": "nadia@example.com",
    "password": "secret-pass-1",
    "role": "doctor",
    "specialty": "Endocrinology",
    "license_no": "BMDC-12345",
}

PATIENT_REG = {
    "name": "Rahim Uddin",
    "email": "rahim@example.com",
    "password": "secret-pass-2",
    "role": "patient",
    "profile": {"sex": "male", "birth_year": 1988, "height_cm": 170},
}


def test_workflow_routes_require_staff_auth(client):
    assert client.get("/patients", headers=NO_AUTH).status_code == 401
    assert client.get("/review/queue", headers=NO_AUTH).status_code == 401
    assert client.get("/report/1", headers=NO_AUTH).status_code == 401


def test_doctor_registration_needs_admin_approval(client):
    # register → pending, login blocked with a clear message
    created = client.post("/auth/register", json=DOCTOR_REG, headers=NO_AUTH)
    assert created.status_code == 201
    assert created.json()["status"] == "pending"

    login = client.post("/auth/login", json={"email": DOCTOR_REG["email"],
                                             "password": DOCTOR_REG["password"]},
                        headers=NO_AUTH)
    assert login.status_code == 403
    assert "awaiting admin approval" in login.json()["detail"]

    # a plain doctor cannot approve; the admin can
    doctor_id = created.json()["id"]
    assert client.post(f"/admin/doctors/{doctor_id}/decision",
                       json={"decision": "approved"}).status_code == 403
    approved = client.post(f"/admin/doctors/{doctor_id}/decision",
                           json={"decision": "approved"}, headers=client.admin_headers)
    assert approved.status_code == 200
    assert approved.json()["status"] == "active"

    # now login works and the token reaches staff routes
    login = client.post("/auth/login", json={"email": DOCTOR_REG["email"],
                                             "password": DOCTOR_REG["password"]},
                        headers=NO_AUTH)
    assert login.status_code == 200
    token = login.json()["token"]
    queue = client.get("/review/queue", headers={"Authorization": f"Bearer {token}"})
    assert queue.status_code == 200


def test_rejected_doctor_cannot_login(client):
    reg = {**DOCTOR_REG, "email": "other@example.com"}
    doctor_id = client.post("/auth/register", json=reg, headers=NO_AUTH).json()["id"]
    client.post(f"/admin/doctors/{doctor_id}/decision",
                json={"decision": "rejected"}, headers=client.admin_headers)
    login = client.post("/auth/login", json={"email": reg["email"],
                                             "password": reg["password"]},
                        headers=NO_AUTH)
    assert login.status_code == 403
    assert "declined" in login.json()["detail"]


def test_role_scoped_login_page(client):
    client.post("/auth/register", json=PATIENT_REG, headers=NO_AUTH)
    # patient credentials on the doctor sign-in page are refused
    wrong_portal = client.post("/auth/login", json={"email": PATIENT_REG["email"],
                                                    "password": PATIENT_REG["password"],
                                                    "role": "doctor"},
                               headers=NO_AUTH)
    assert wrong_portal.status_code == 403


def test_patient_sees_only_own_visits_and_reports(client):
    # patient registers → active immediately, linked Patient row, empty dashboard
    reg = client.post("/auth/register", json=PATIENT_REG, headers=NO_AUTH).json()
    assert reg["status"] == "active"
    assert reg["patient_id"] is not None
    token = client.post("/auth/login", json={"email": PATIENT_REG["email"],
                                             "password": PATIENT_REG["password"]},
                        headers=NO_AUTH).json()["token"]
    patient_headers = {"Authorization": f"Bearer {token}"}

    dash = client.get("/me/dashboard", headers=patient_headers)
    assert dash.status_code == 200
    assert dash.json()["items"] == []

    # the doctor records a visit for a DIFFERENT patient and approves it
    other_id = client.post("/patients", json={"name": "Someone Else", "sex": "female",
                                              "birth_year": 1990, "height_cm": 160}).json()["id"]
    assessment = client.post(f"/patients/{other_id}/visits",
                             json={"weight_kg": 60, "biomarkers": {}}).json()
    client.approve(assessment["id"])
    other_visit = assessment["visit_id"]

    # the patient cannot read someone else's approved report; staff can
    assert client.get(f"/report/{other_visit}",
                      headers=patient_headers).status_code == 403
    assert client.get(f"/report/{other_visit}").status_code == 200

    # patients cannot reach staff routes
    assert client.get("/patients", headers=patient_headers).status_code == 403
    assert client.get("/admin/stats", headers=patient_headers).status_code == 403


def test_doctor_creates_patient_login(client):
    # doctor registers a walk-in patient, then sets up their login
    patient_id = client.post("/patients", json={"name": "Walk In", "sex": "male",
                                                "birth_year": 1975, "height_cm": 168}).json()["id"]
    assert client.get(f"/patients/{patient_id}/account").json() == {"email": None, "phone": None}

    created = client.post(f"/patients/{patient_id}/account",
                          json={"email": "walkin@example.com", "password": "walkin-pass-1"})
    assert created.status_code == 201
    assert created.json()["role"] == "patient"
    assert created.json()["patient_id"] == patient_id
    assert client.get(f"/patients/{patient_id}/account").json() == {"email": "walkin@example.com", "phone": None}

    # the patient can sign in immediately and sees their (empty) dashboard
    login = client.post("/auth/login", json={"email": "walkin@example.com",
                                             "password": "walkin-pass-1"}, headers=NO_AUTH)
    assert login.status_code == 200
    dash = client.get("/me/dashboard",
                      headers={"Authorization": f"Bearer {login.json()['token']}"})
    assert dash.status_code == 200
    assert dash.json()["patient"]["name"] == "Walk In"

    # one login per patient; duplicate emails rejected
    assert client.post(f"/patients/{patient_id}/account",
                       json={"email": "x@example.com", "password": "password123"}).status_code == 409


def test_admin_patient_list_shows_linked_accounts(client):
    client.post("/auth/register", json=PATIENT_REG, headers=NO_AUTH)
    client.post("/patients", json={"name": "No Login", "sex": "female",
                                   "birth_year": 1992, "height_cm": 155})

    # admin-only
    assert client.get("/admin/patients").status_code == 403
    rows = client.get("/admin/patients", headers=client.admin_headers)
    assert rows.status_code == 200
    by_name = {r["patient"]["name"]: r["account_email"] for r in rows.json()}
    assert by_name["Rahim Uddin"] == "rahim@example.com"
    assert by_name["No Login"] is None


def test_duplicate_email_rejected(client):
    assert client.post("/auth/register", json=PATIENT_REG, headers=NO_AUTH).status_code == 201
    assert client.post("/auth/register", json=PATIENT_REG, headers=NO_AUTH).status_code == 409


def test_a_self_registered_patient_can_record_where_they_are_injured(client):
    # engine 0.16.0: the registration profile takes the injured body regions
    # as the staff forms do, and refuses a region the exercise dataset does not rate
    profile = {"sex": "female", "birth_year": 1979, "height_cm": 152, "injuries": ["knee"]}
    bad = {**PATIENT_REG, "email": "bad-region@example.com",
           "profile": {**profile, "injuries": ["tail"]}}
    assert client.post("/auth/register", json=bad, headers=NO_AUTH).status_code == 422
    reg = client.post("/auth/register", json={**PATIENT_REG, "email": "knee@example.com",
                                              "profile": profile}, headers=NO_AUTH).json()
    # a self-registered patient has no doctor until one takes them on
    claimed = client.post(f"/patients/{reg['patient_id']}/claim")
    assert claimed.status_code == 200 and claimed.json()["injuries"] == ["knee"]


# --- phone numbers and lost passwords (src/api/accounts.py) -------------------

PHONE_PATIENT = {
    "name": "Salma Begum", "phone": "01712-345678", "password": "salma-pass-1",
    "role": "patient", "profile": {"sex": "female", "birth_year": 1979, "height_cm": 152},
}


def _sign_in(client, login, password):
    return client.post("/auth/login", json={"login": login, "password": password}, headers=NO_AUTH)


def test_phone_numbers_are_kept_in_one_form(client):
    from src.core.phone import normalize_phone
    for written in ("01712345678", "01712-345678", "+880 1712 345678", "8801712345678", "(017) 1234-5678"):
        assert normalize_phone(written) == "+8801712345678", written
    assert normalize_phone("+44 7911 123456") == "+447911123456"
    for wrong in ("12345", "02-9661234", "01212345678", "abc"):
        assert normalize_phone(wrong) is None, wrong


def test_a_patient_registers_and_signs_in_with_a_phone_number(client):
    reg = client.post("/auth/register", json=PHONE_PATIENT, headers=NO_AUTH)
    assert reg.status_code == 201, reg.text
    assert reg.json()["email"] is None and reg.json()["phone"] == "+8801712345678"
    # however the number is typed
    for written in ("01712345678", "+8801712345678", "01712 345678"):
        login = _sign_in(client, written, "salma-pass-1")
        assert login.status_code == 200, written
    assert _sign_in(client, "01712345678", "wrong-pass-1").status_code == 401
    # the same number cannot make a second account, written another way
    again = client.post("/auth/register", json={**PHONE_PATIENT, "phone": "+880 1712 345678"},
                        headers=NO_AUTH)
    assert again.status_code == 409


def test_an_account_needs_an_email_or_a_phone_and_a_doctor_an_email(client):
    neither = {k: v for k, v in PHONE_PATIENT.items() if k != "phone"}
    assert client.post("/auth/register", json=neither, headers=NO_AUTH).status_code == 422
    assert client.post("/auth/register", json={**PHONE_PATIENT, "phone": "12345"},
                       headers=NO_AUTH).status_code == 422
    doctor = {k: v for k, v in DOCTOR_REG.items() if k != "email"}
    assert client.post("/auth/register", json={**doctor, "phone": "01812345678"},
                       headers=NO_AUTH).status_code == 422
    # a doctor sets up a walk-in patient's login with a phone number
    patient_id = client.post("/patients", json={"name": "Walk In", "sex": "male",
                                                "birth_year": 1975, "height_cm": 168}).json()["id"]
    created = client.post(f"/patients/{patient_id}/account",
                          json={"phone": "01912 000111", "password": "walkin-pass-1"})
    assert created.status_code == 201
    assert client.get(f"/patients/{patient_id}/account").json() == {"email": None, "phone": "+8801912000111"}
    assert _sign_in(client, "01912000111", "walkin-pass-1").status_code == 200


def test_the_doctor_resets_a_forgotten_password(client):
    reg = client.post("/auth/register", json=PHONE_PATIENT, headers=NO_AUTH).json()
    patient_id = reg["patient_id"]
    old_session = {"Authorization": f"Bearer {_sign_in(client, '01712345678', 'salma-pass-1').json()['token']}"}
    assert client.get("/me/dashboard", headers=old_session).status_code == 200

    # not this doctor's patient yet: the reset answers as if there were none
    assert client.post(f"/patients/{patient_id}/account/password").status_code == 404
    client.post(f"/patients/{patient_id}/claim")
    reset = client.post(f"/patients/{patient_id}/account/password")
    assert reset.status_code == 200
    temporary = reset.json()["temporary_password"]
    assert len(temporary) == 14 and temporary.count("-") == 2

    # the old password and the old session (a lost phone) stop working
    assert _sign_in(client, "01712345678", "salma-pass-1").status_code == 401
    assert client.get("/me/dashboard", headers=old_session).status_code == 401

    # the temporary password signs in, and the account can do nothing but replace it
    login = _sign_in(client, "01712345678", temporary)
    assert login.status_code == 200 and login.json()["user"]["must_change_password"] is True
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    assert client.get("/me/dashboard", headers=headers).status_code == 403
    assert client.get("/auth/me", headers=headers).json()["must_change_password"] is True
    assert client.post("/auth/password", headers=headers, json={
        "current_password": "not-it-at-all", "new_password": "salma-new-pass"}).status_code == 403
    assert client.post("/auth/password", headers=headers, json={
        "current_password": temporary, "new_password": temporary}).status_code == 422
    changed = client.post("/auth/password", headers=headers, json={
        "current_password": temporary, "new_password": "salma-new-pass"})
    assert changed.status_code == 200 and changed.json()["user"]["must_change_password"] is False
    fresh = {"Authorization": f"Bearer {changed.json()['token']}"}
    assert client.get("/me/dashboard", headers=fresh).status_code == 200
    assert _sign_in(client, "01712345678", "salma-new-pass").status_code == 200

    actions = [row["action"] for row in client.get("/admin/audit", headers=client.admin_headers).json()]
    assert "user.password.reset" in actions and "user.password.change" in actions
    # the password itself is never written to the log
    log = client.get("/admin/audit", headers=client.admin_headers).text
    assert temporary not in log and "salma-new-pass" not in log


def test_the_admin_resets_a_doctors_password_but_not_an_admins(client):
    users = {u["email"]: u["id"] for u in client.get("/admin/users", headers=client.admin_headers).json()}
    reset = client.post(f"/admin/users/{users['doctor@test.local']}/password", headers=client.admin_headers)
    assert reset.status_code == 200
    login = _sign_in(client, "doctor@test.local", reset.json()["temporary_password"])
    assert login.json()["user"]["must_change_password"] is True
    assert client.post(f"/admin/users/{users['admin@test.local']}/password",
                       headers=client.admin_headers).status_code == 403
    # only an admin resets this way
    assert client.post(f"/admin/users/{users['doctor@test.local']}/password",
                       headers=login_headers(login)).status_code == 403


def login_headers(login) -> dict:
    return {"Authorization": f"Bearer {login.json()['token']}"}
