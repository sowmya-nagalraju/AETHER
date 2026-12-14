
from datetime import datetime, timezone

from app.core.config import settings
from app.models.auth_session import AuthSession
from app.models.user import User
from sqlalchemy import select
from datetime import datetime, timedelta, timezone


def test_register_endpoint(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "AETHER Test User",
            "email": "api.test@example.com",
            "password": "Aether-API-Test-2026!",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["full_name"] == "AETHER Test User"
    assert data["email"] == "api.test@example.com"
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data

    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_email_endpoint(client):
    payload = {
        "full_name": "Duplicate User",
        "email": "duplicate.api@example.com",
        "password": "Aether-API-Test-2026!",
    }

    first_response = client.post(
        "/api/auth/register",
        json=payload,
    )

    second_response = client.post(
        "/api/auth/register",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_invalid_email_endpoint(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Invalid Email User",
            "email": "not-an-email",
            "password": "Aether-API-Test-2026!",
        },
    )

    assert response.status_code == 422


def test_register_short_password_endpoint(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Short Password User",
            "email": "short.password@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_login_sets_secure_cookie_attributes(client):
    password = "Aether-Login-Cookie-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Cookie Test User",
            "email": "cookie.test@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={
            "email": "cookie.test@example.com",
            "password": password,
        },
    )

    assert response.status_code == 200

    cookie = response.cookies.get(settings.AUTH_COOKIE_NAME)

    assert cookie is not None
    assert response.json()["email"] == "cookie.test@example.com"

    set_cookie = response.headers["set-cookie"].lower()

    assert "httponly" in set_cookie
    assert f"max-age={settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60}" in set_cookie
    assert f"samesite={settings.AUTH_COOKIE_SAMESITE}" in set_cookie

    if settings.AUTH_COOKIE_SECURE:
        assert "secure" in set_cookie
    else:
        assert "secure" not in set_cookie


def test_login_rejects_invalid_credentials(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknown.login@example.com",
            "password": "Aether-Invalid-Password-2026!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."
    assert settings.AUTH_COOKIE_NAME not in response.cookies


def test_logout_revokes_session_and_deletes_cookie(client):
    password = "Aether-Logout-Test-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Logout Test User",
            "email": "logout.test@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "logout.test@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200
    assert settings.AUTH_COOKIE_NAME in client.cookies

    me_before_logout = client.get("/api/auth/me")
    assert me_before_logout.status_code == 200

    logout = client.post("/api/auth/logout")

    assert logout.status_code == 200
    assert logout.json()["message"] == "Successfully logged out."

    set_cookie = logout.headers["set-cookie"].lower()

    assert settings.AUTH_COOKIE_NAME.lower() in set_cookie
    assert "max-age=0" in set_cookie

    me_after_logout = client.get("/api/auth/me")

    assert me_after_logout.status_code == 401


def test_logout_revokes_persistent_session(client, db_session):
    password = "Aether-Session-Revoke-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Session Revoke User",
            "email": "session.revoke@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "session.revoke@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    user = db_session.scalar(
        select(User).where(
            User.email == "session.revoke@example.com"
        )
    )

    assert user is not None

    auth_session = db_session.scalar(
        select(AuthSession).where(
            AuthSession.user_id == user.id
        )
    )

    assert auth_session is not None
    assert auth_session.revoked_at is None

    logout = client.post("/api/auth/logout")

    assert logout.status_code == 200

    db_session.refresh(auth_session)

    assert auth_session.revoked_at is not None
    assert auth_session.revoked_at.tzinfo is not None
    assert auth_session.revoked_at <= datetime.now(timezone.utc)

def test_expired_session_is_rejected(client, db_session):
    password = "Aether-Expired-Session-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Expired Session User",
            "email": "expired.session@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "expired.session@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    user = db_session.scalar(
        select(User).where(
            User.email == "expired.session@example.com"
        )
    )

    assert user is not None

    auth_session = db_session.scalar(
        select(AuthSession).where(
            AuthSession.user_id == user.id
        )
    )

    assert auth_session is not None

    auth_session.expires_at = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    db_session.flush()

    response = client.get("/api/auth/me")

    assert response.status_code == 401
