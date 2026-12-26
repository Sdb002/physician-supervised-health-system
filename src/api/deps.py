from collections.abc import Generator
from datetime import datetime, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.core.security import decode_token, issued_at
from src.db.models import User
from src.db.session import SessionLocal

_bearer = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_signed_in_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """The account a valid session belongs to, whether or not it still has
    to choose a new password. Only /auth/me and /auth/password use this
    directly; every other route goes through get_current_user."""
    if credentials is None:
        raise HTTPException(401, "not authenticated — sign in first")
    payload = decode_token(credentials.credentials)
    if payload is None:
        raise HTTPException(401, "session expired or invalid — please sign in again")
    user = db.get(User, payload.get("uid"))
    if user is None or user.status != "active":
        raise HTTPException(401, "account not found or no longer active")
    # a password reset or change signs out every session from before it
    if user.password_changed_at is not None and issued_at(payload) < _seconds(user.password_changed_at):
        raise HTTPException(401, "session expired or invalid — please sign in again")
    return user


def get_current_user(user: User = Depends(get_signed_in_user)) -> User:
    """A signed-in account that may use the app: one given a temporary
    password can do nothing else until it has chosen its own."""
    if user.must_change_password:
        raise HTTPException(403, "choose a new password before you go on")
    return user


def _seconds(moment: datetime) -> float:
    """Seconds since the epoch, to the millisecond as a token's "iat" is: a
    session signed in the same millisecond as the change still counts."""
    if moment.tzinfo is None:  # stored as UTC
        moment = moment.replace(tzinfo=timezone.utc)
    return int(moment.timestamp() * 1000) / 1000


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, f"this action requires role: {' or '.join(roles)}")
        return user

    return dependency


require_staff = require_roles("doctor", "admin")
require_admin = require_roles("admin")
require_patient = require_roles("patient")
