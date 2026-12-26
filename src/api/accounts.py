"""What an account signs in with, and getting back into one.

A patient signs in with an email address or a mobile number (many patients
have a phone and no email); staff always with an email, which the audit log
names them by. A patient who forgets their password asks their doctor (or
an admin), who gives the account a one-time temporary password: no email or
SMS service is needed. Until the patient has chosen a new one the account
can do nothing else (src/api/deps.py), and the reset signs out every
session from before it, so a lost phone stops working too.
"""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.core import audit
from src.core.phone import normalize_phone
from src.core.security import hash_password, temporary_password
from src.db.models import User, utcnow


def sign_in_names(db: Session, email: str | None, phone: str | None) -> tuple[str | None, str | None]:
    """(email, phone) for a new account, the phone in its stored form;
    422 for a number that is not one, or for neither, 409 for one taken."""
    email = email.strip().lower() if email else None
    number = None
    if phone:
        number = normalize_phone(phone)
        if number is None:
            raise HTTPException(
                422, "that is not a mobile number we can use: write it as 01XXXXXXXXX, "
                     "or with its country code (+...)")
    if not email and not number:
        raise HTTPException(422, "give an email address or a mobile number to sign in with")
    if email and db.scalars(select(User).where(User.email == email)).first() is not None:
        raise HTTPException(409, "an account with this email already exists")
    if number and db.scalars(select(User).where(User.phone == number)).first() is not None:
        raise HTTPException(409, "an account with this phone number already exists")
    return email, number


def find_by_sign_in_name(db: Session, login: str) -> tuple[str, User | None]:
    """The account an email address or phone number signs in to, and the key
    failed attempts are counted under."""
    login = login.strip()
    if "@" in login:
        email = login.lower()
        return email, db.scalars(select(User).where(User.email == email)).first()
    number = normalize_phone(login)
    if number is None:
        return login.lower(), None
    return number, db.scalars(select(User).where(User.phone == number)).first()


def sign_in_name(user: User) -> str:
    """What the audit log calls an account."""
    return user.email or user.phone or f"user {user.id}"


def set_password(user: User, password: str, *, temporary: bool) -> None:
    user.password_hash = hash_password(password)
    user.must_change_password = temporary
    # sessions signed before now are refused from here on
    user.password_changed_at = utcnow()


def reset_password(db: Session, user: User, *, actor: str, detail: dict | None = None) -> str:
    """Give the account a temporary password and return it; the person who
    reset it hands it over, and the owner chooses their own at next sign-in.
    The password itself is not logged."""
    if user.role == "admin":
        raise HTTPException(403, "an admin's password is set in the server's configuration")
    password = temporary_password()
    set_password(user, password, temporary=True)
    audit.record(db, actor=actor, action="user.password.reset", entity="user",
                 entity_id=user.id, detail=detail or {})
    db.commit()
    return password
