import hashlib
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import settings


password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    return password_hasher.verify(
        plain_password,
        hashed_password,
    )


def hash_token_id(token_id: str) -> str:
    if not token_id or not token_id.strip():
        raise ValueError("Token identifier cannot be empty.")

    return hashlib.sha256(
        token_id.encode("utf-8")
    ).hexdigest()


def create_access_token(subject: str) -> str:
    if not subject or not subject.strip():
        raise ValueError("Token subject cannot be empty.")

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": subject,
        "jti": str(uuid4()),
        "iat": now,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "require": ["sub", "jti", "iat", "exp"],
            },
        )

        subject = payload.get("sub")
        token_id = payload.get("jti")

        if not isinstance(subject, str) or not subject.strip():
            return None

        if not isinstance(token_id, str) or not token_id.strip():
            return None

        return payload

    except (InvalidTokenError, TypeError, ValueError):
        return None