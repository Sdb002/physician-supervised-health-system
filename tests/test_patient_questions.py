"""A patient sends their doctor a question the plan assistant could not
answer; the doctor replies from their inbox (src/api/routes/chat.py,
src/api/routes/questions.py). The question reaches the patient's own doctor
and nobody else (an admin oversees all, as for every record), the reply is
the doctor's own words, and both are in the audit log."""

import pytest

from src.api.routes.chat import MAX_OPEN_QUESTIONS
from tests.test_patient_access import _other_doctor

NO_AUTH = {"Authorization": ""}
PATIENT = {
    "name": "Salma Akter", "email": "salma@example.com", "password": "secret-pass-3",
    "role": "patient", "profile": {"sex": "female", "birth_year": 1975, "height_cm": 152},
}


def _sign_in(client, account=PATIENT) -> tuple[dict, int]:
    reg = client.post("/auth/register", json=account, headers=NO_AUTH).json()
    token = client.post("/auth/login", json={"email": account["email"], "password": account["password"]},
                        headers=NO_AUTH).json()["token"]
    return {"Authorization": f"Bearer {token}"}, reg["patient_id"]


@pytest.fixture()
def patient(client):
    """A patient of the test doctor, signed in, with an approved plan."""
    headers, patient_id = _sign_in(client)
    client.post(f"/patients/{patient_id}/claim")
    assessment = client.post(f"/patients/{patient_id}/visits", json={
        "weight_kg": 64, "biomarkers": {"fasting_glucose": 140}}).json()
    client.approve(assessment["id"])
    return headers, patient_id, assessment["visit_id"]


def test_a_question_reaches_the_patients_doctor_and_the_reply_comes_back(client, patient):
    headers, patient_id, visit_id = patient
    sent = client.post("/me/questions", headers=headers, json={
        "question": "Can I take my tablets with tea?", "context_kind": "medicine"})
    assert sent.status_code == 201
    assert sent.json()["context"] == {"kind": "medicine", "visit_id": visit_id}

    assert client.get("/questions/count").json() == {"open": 1}
    inbox = client.get("/questions").json()
    assert [(q["patient_name"], q["question"]) for q in inbox] == [
        ("Salma Akter", "Can I take my tablets with tea?")]

    replied = client.post(f"/questions/{inbox[0]['id']}/answer",
                          json={"answer": "Yes, but take them an hour before tea."})
    assert replied.status_code == 200 and replied.json()["answered_by"] == "Dr Test"
    assert client.get("/questions/count").json() == {"open": 0}
    assert [q["question"] for q in client.get("/questions?status=answered").json()] == [
        "Can I take my tablets with tea?"]

    mine = client.get("/me/questions", headers=headers).json()
    assert mine[0]["answer"] == "Yes, but take them an hour before tea." and mine[0]["seen_at"] is None
    assert client.post("/me/questions/seen", headers=headers).json() == {"seen": 1}
    assert client.get("/me/questions", headers=headers).json()[0]["seen_at"] is not None

    actions = [(e["action"], e["actor"]) for e in client.get("/admin/audit?limit=50",
                                                          headers=client.admin_headers).json()]
    assert ("question.asked", "salma@example.com") in actions
    assert ("question.answered", "doctor@test.local") in actions


def test_another_doctor_never_sees_or_answers_it(client, patient):
    headers, _, _ = patient
    question = client.post("/me/questions", headers=headers, json={"question": "Is my sugar high?"}).json()
    other = _other_doctor(client)
    assert client.get("/questions", headers=other).json() == []
    assert client.get("/questions/count", headers=other).json() == {"open": 0}
    assert client.post(f"/questions/{question['id']}/answer", headers=other,
                       json={"answer": "not my patient"}).status_code == 404
    # an admin oversees every patient's questions
    assert len(client.get("/questions", headers=client.admin_headers).json()) == 1


def test_a_patient_without_a_doctor_has_no_one_to_ask(client):
    headers, _ = _sign_in(client, {**PATIENT, "email": "alone@example.com"})
    refused = client.post("/me/questions", headers=headers, json={"question": "Hello?"})
    assert refused.status_code == 409


def test_what_a_question_and_a_reply_may_be(client, patient):
    headers, _, _ = patient
    for body in ({"question": "   "}, {"question": "x" * 1001},
                 {"question": "ok", "context_kind": "prescription"}):
        assert client.post("/me/questions", headers=headers, json=body).status_code == 422, body
    question = client.post("/me/questions", headers=headers, json={"question": "Walk after dinner?"}).json()
    assert client.post(f"/questions/{question['id']}/answer", json={"answer": " "}).status_code == 422
    assert client.post(f"/questions/{question['id']}/answer", json={"answer": "Yes."}).status_code == 200
    assert client.post(f"/questions/{question['id']}/answer", json={"answer": "Again"}).status_code == 409


def test_a_patient_can_keep_only_so_many_questions_waiting(client, patient):
    headers, _, _ = patient
    for n in range(MAX_OPEN_QUESTIONS):
        assert client.post("/me/questions", headers=headers, json={"question": f"Q{n}"}).status_code == 201
    assert client.post("/me/questions", headers=headers, json={"question": "one more"}).status_code == 429


def test_the_inbox_is_for_staff_and_the_questions_for_patients(client, patient):
    headers, _, _ = patient
    assert client.get("/questions", headers=headers).status_code == 403
    assert client.get("/me/questions").status_code == 403  # the doctor
    assert client.post("/me/questions", json={"question": "as a doctor"}).status_code == 403
