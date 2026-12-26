"""Accounts and sessions.

Patients activate immediately (their account is linked to a new Patient row)
and sign in with an email address or a mobile number. Doctors register with
an email as ``pending`` and cannot sign in until an admin approves them via
the /admin routes. Admins are provisioned at startup, never self-registered.
A password a doctor or admin reset (src/api/accounts.py) has to be replaced
here, at /auth/password, before the account can do anything else.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.accounts import find_by_sign_in_name, set_password, sign_in_name, sign_in_names
from src.api.deps import get_db, get_signed_in_user
from src.api.schemas import LoginIn, LoginOut, PasswordChange, RegisterIn, UserOut
from src.api.services import excluded_food_entries
from src.core import audit
from src.core.rate_limit import login_allowed, record_login_failure, record_login_success
from src.core.security import create_token, hash_password, verify_password
from src.db.models import Patient, User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    if payload.role == "doctor" and not payload.email:
        raise HTTPException(422, "a doctor registers with an email address")
    email, phone = sign_in_names(db, payload.email, payload.phone)

    user = User(
        email=email,
        phone=phone,
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        role=payload.role,
    )
    if payload.role == "doctor":
        user.status = "pending"
        user.specialty = payload.specialty.strip()
        user.license_no = payload.license_no.strip()
    else:
        if payload.profile is None:
            raise HTTPException(422, "patient registration requires a health profile")
        try:
            does_not_eat = excluded_food_entries(payload.profile.excluded_foods)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        patient = Patient(
            name=payload.name.strip(),
            sex=payload.profile.sex,
            birth_year=payload.profile.birth_year,
            height_cm=payload.profile.height_cm,
            pregnant=payload.profile.pregnant,
            pregnancy_trimester=payload.profile.pregnancy_trimester,
            conditions=payload.profile.conditions,
            dietary_restrictions=payload.profile.dietary_restrictions,
            excluded_foods=does_not_eat,
            fitness_level=payload.profile.fitness_level,
            activity_level=payload.profile.activity_level,
            injuries=payload.profile.injuries,
            notes="self-registered account",
        )
        db.add(patient)
        db.flush()
        user.status = "active"
        user.patient_id = patient.id

    db.add(user)
    db.flush()
    audit.record(db, actor=sign_in_name(user), action=f"user.register.{payload.role}",
                 entity="user", entity_id=user.id)
    db.commit()
    return user


@router.post("/login", response_model=LoginOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    key, user = find_by_sign_in_name(db, payload.login)
    if not login_allowed(key):
        raise HTTPException(429, "too many failed sign-in attempts — try again in a few minutes")

    if user is None or not verify_password(payload.password, user.password_hash):
        record_login_failure(key)
        raise HTTPException(401, "incorrect email, phone number or password")
    record_login_success(key)
    if user.status == "pending":
        raise HTTPException(
            403, "your registration is awaiting admin approval — try again later"
        )
    if user.status == "rejected":
        raise HTTPException(403, "your registration was declined by the admin")
    if payload.role is not None and user.role != payload.role:
        raise HTTPException(
            403,
            f"this is a {user.role} account — use the {user.role} sign-in page",
        )
    return LoginOut(token=create_token(user.id, user.role), user=user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_signed_in_user)):
    return user


@router.post("/password", response_model=LoginOut)
def change_password(payload: PasswordChange, user: User = Depends(get_signed_in_user),
                    db: Session = Depends(get_db)):
    """Choose a new password, given the current (or temporary) one. Every
    other session of the account is signed out; this one gets a new token."""
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(403, "the current password is not right")
    if payload.new_password == payload.current_password:
        raise HTTPException(422, "choose a password different from the current one")
    was_temporary = user.must_change_password
    set_password(user, payload.new_password, temporary=False)
    audit.record(db, actor=sign_in_name(user), action="user.password.change", entity="user",
                 entity_id=user.id, detail={"replaced_temporary": was_temporary})
    db.commit()
    return LoginOut(token=create_token(user.id, user.role), user=user)
