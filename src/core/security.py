"""Password hashing and signed session tokens.

Deliberately stdlib-only (pbkdf2 + HMAC): this machine cannot compile native
wheels (see README), so bcrypt/jose are out. Token format:
``base64url(json payload).hex(hmac_sha256(payload))`` signed with SECRET_KEY.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time

from src.core.config import settings

_PBKDF2_ITERATIONS = 200_000
TOKEN_TTL_SECONDS = 7 * 24 * 3600  # 7 days


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _scheme, iterations, salt, expected = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False


def _sign(payload_b64: bytes) -> str:
    return hmac.new(settings.secret_key.encode("utf-8"), payload_b64, hashlib.sha256).hexdigest()


def create_token(user_id: int, role: str) -> str:
    # to the millisecond: a session signed just before a password reset, in
    # the same second, must still count as before it
    now = time.time()
    payload = {"uid": user_id, "role": role, "iat": int(now * 1000) / 1000,
               "exp": int(now) + TOKEN_TTL_SECONDS}
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8"))
    return f"{payload_b64.decode('ascii')}.{_sign(payload_b64)}"


def decode_token(token: str) -> dict | None:
    """Return the payload if the signature is valid and not expired, else None."""
    try:
        payload_b64, signature = token.rsplit(".", 1)
        if not hmac.compare_digest(_sign(payload_b64.encode("ascii")), signature):
            return None
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except (ValueError, TypeError):
        return None


def issued_at(payload: dict) -> float:
    """When a token was signed (seconds since the epoch). Tokens from before
    "iat" was written carry only their expiry, TOKEN_TTL_SECONDS after it."""
    return float(payload.get("iat", payload.get("exp", 0) - TOKEN_TTL_SECONDS))


# no 0/o, 1/l/i: a temporary password is read out or copied by hand
_TEMPORARY_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def temporary_password() -> str:
    """A one-time password a doctor or admin gives a patient who lost theirs:
    three groups of four ("k7mp-3wqa-9txr"), about 59 bits."""
    return "-".join("".join(secrets.choice(_TEMPORARY_ALPHABET) for _ in range(4))
                    for _ in range(3))
