from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token_id,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def get_user_by_email(
    db: Session,
    email: str,
) -> User | None:
    statement = select(User).where(User.email == email)

    return db.scalar(statement)


def register_user(
    db: Session,
    user_data: UserRegister,
) -> User:
    existing_user = get_user_by_email(
        db,
        user_data.email,
    )

    if existing_user is not None:
        raise EmailAlreadyRegisteredError(
            "An account with this email already exists."
        )

    user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise EmailAlreadyRegisteredError(
            "An account with this email already exists."
        ) from None

    return user


def authenticate_user(
    db: Session,
    login_data: UserLogin,
) -> tuple[User, str]:
    user = get_user_by_email(
        db,
        login_data.email,
    )

    if user is None:
        raise InvalidCredentialsError(
            "Invalid email or password."
        )

    if not verify_password(
        login_data.password,
        user.password_hash,
    ):
        raise InvalidCredentialsError(
            "Invalid email or password."
        )

    if not user.is_active:
        raise InvalidCredentialsError(
            "Invalid email or password."
        )

    access_token = create_access_token(str(user.id))
    payload = decode_access_token(access_token)

    if payload is None:
        raise RuntimeError(
            "The generated authentication token could not be validated."
        )

    token_id = payload["jti"]
    expires_at = datetime.fromtimestamp(
        payload["exp"],
        tz=timezone.utc,
    )

    auth_session = AuthSession(
        user_id=user.id,
        token_id_hash=hash_token_id(token_id),
        expires_at=expires_at,
    )

    try:
        db.add(auth_session)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return user, access_token