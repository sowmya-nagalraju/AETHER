
from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token, hash_token_id
from app.db.database import get_db
from app.models.auth_session import AuthSession
from app.models.user import User


@dataclass
class AuthContext:
    user: User
    auth_session: AuthSession


def get_current_auth_context(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthContext:
    token = request.cookies.get(settings.AUTH_COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    subject = payload.get("sub")
    token_id = payload.get("jti")

    try:
        user_id = int(subject)

        if user_id <= 0:
            raise ValueError

    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    if not isinstance(token_id, str) or not token_id.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    now = datetime.now(timezone.utc)

    session_statement = select(AuthSession).where(
        AuthSession.user_id == user_id,
        AuthSession.token_id_hash == hash_token_id(token_id),
        AuthSession.revoked_at.is_(None),
        AuthSession.expires_at > now,
    )

    auth_session = db.scalar(session_statement)

    if auth_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication session is unavailable or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_statement = select(User).where(
        User.id == user_id,
        User.is_active.is_(True),
    )

    user = db.scalar(user_statement)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is unavailable.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthContext(
        user=user,
        auth_session=auth_session,
    )


def get_current_user(
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> User:
    return auth_context.user
