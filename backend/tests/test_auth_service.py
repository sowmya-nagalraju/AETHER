from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.core.security import (
    decode_access_token,
    hash_token_id,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister
from app.services.auth_service import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)


def test_register_user(db_session):
    password = "Aether-Test-Password-2026!"

    user_data = UserRegister(
        full_name="Test User",
        email="test.user@example.com",
        password=password,
    )

    user = register_user(db_session, user_data)

    assert user.id is not None
    assert user.email == "test.user@example.com"
    assert user.full_name == "Test User"
    assert user.is_active is True

    assert user.password_hash != password
    assert verify_password(password, user.password_hash)


def test_register_duplicate_email(db_session):
    first_user = UserRegister(
        full_name="First User",
        email="duplicate@example.com",
        password="Aether-Test-Password-2026!",
    )

    second_user = UserRegister(
        full_name="Second User",
        email="DUPLICATE@example.com",
        password="Another-Test-Password-2026!",
    )

    register_user(db_session, first_user)

    with pytest.raises(EmailAlreadyRegisteredError):
        register_user(db_session, second_user)

    users = (
        db_session.query(User)
        .filter(User.email == "duplicate@example.com")
        .all()
    )

    assert len(users) == 1


def test_authenticate_user_success(db_session):
    password = "Aether-Login-Password-2026!"

    user = register_user(
        db_session,
        UserRegister(
            full_name="Login Test User",
            email="login.test@example.com",
            password=password,
        ),
    )

    authenticated_user, access_token = authenticate_user(
        db_session,
        UserLogin(
            email="LOGIN.TEST@example.com",
            password=password,
        ),
    )

    assert authenticated_user.id == user.id
    assert access_token

    payload = decode_access_token(access_token)

    assert payload is not None
    assert payload["sub"] == str(user.id)
    assert payload["jti"]


def test_authenticate_user_wrong_password(db_session):
    register_user(
        db_session,
        UserRegister(
            full_name="Wrong Password User",
            email="wrong.password@example.com",
            password="Aether-Correct-Password-2026!",
        ),
    )

    with pytest.raises(InvalidCredentialsError):
        authenticate_user(
            db_session,
            UserLogin(
                email="wrong.password@example.com",
                password="Aether-Wrong-Password-2026!",
            ),
        )


def test_authenticate_user_nonexistent_email(db_session):
    with pytest.raises(InvalidCredentialsError):
        authenticate_user(
            db_session,
            UserLogin(
                email="unknown@example.com",
                password="Aether-Test-Password-2026!",
            ),
        )


def test_authenticate_inactive_user(db_session):
    user = register_user(
        db_session,
        UserRegister(
            full_name="Inactive User",
            email="inactive@example.com",
            password="Aether-Test-Password-2026!",
        ),
    )

    user.is_active = False
    db_session.commit()

    with pytest.raises(InvalidCredentialsError):
        authenticate_user(
            db_session,
            UserLogin(
                email="inactive@example.com",
                password="Aether-Test-Password-2026!",
            ),
        )


def test_authenticate_user_creates_persistent_session(db_session):
    password = "Aether-Persistent-Session-2026!"

    user = register_user(
        db_session,
        UserRegister(
            full_name="Session Test User",
            email="session.test@example.com",
            password=password,
        ),
    )

    authenticated_user, access_token = authenticate_user(
        db_session,
        UserLogin(
            email="session.test@example.com",
            password=password,
        ),
    )

    payload = decode_access_token(access_token)

    assert payload is not None
    assert authenticated_user.id == user.id

    auth_session = db_session.scalar(
        select(AuthSession).where(
            AuthSession.user_id == user.id
        )
    )

    assert auth_session is not None
    assert auth_session.user_id == user.id

    assert auth_session.token_id_hash == hash_token_id(
        payload["jti"]
    )

    assert auth_session.token_id_hash != payload["jti"]
    assert auth_session.revoked_at is None
    assert auth_session.created_at is not None

    expected_expiry = datetime.fromtimestamp(
        payload["exp"],
        tz=timezone.utc,
    )

    assert int(auth_session.expires_at.timestamp()) == int(
        expected_expiry.timestamp()
    )

def test_failed_login_does_not_create_session(db_session):
    register_user(
        db_session,
        UserRegister(
            full_name="Failed Session User",
            email="failed.session@example.com",
            password="Aether-Correct-Password-2026!",
        ),
    )

    with pytest.raises(InvalidCredentialsError):
        authenticate_user(
            db_session,
            UserLogin(
                email="failed.session@example.com",
                password="Aether-Wrong-Password-2026!",
            ),
        )

    user = db_session.scalar(
        select(User).where(
            User.email == "failed.session@example.com"
        )
    )

    assert user is not None

    sessions = db_session.scalars(
        select(AuthSession).where(
            AuthSession.user_id == user.id
        )
    ).all()

    assert sessions == []