from app.core.config import settings
from app.core.csrf import is_trusted_origin, normalize_origin


def test_normalize_valid_origin():
    assert normalize_origin("http://localhost:5173") == (
        "http://localhost:5173"
    )


def test_normalize_default_port():
    assert normalize_origin("https://example.com:443") == (
        "https://example.com"
    )


def test_normalize_rejects_path():
    assert normalize_origin("https://example.com/path") is None


def test_normalize_rejects_invalid_scheme():
    assert normalize_origin("javascript://example.com") is None


def test_normalize_rejects_invalid_origin():
    assert normalize_origin("not-a-valid-origin") is None


def test_trusted_origin_is_accepted():
    assert is_trusted_origin(
        "http://localhost:5173",
        settings.TRUSTED_ORIGINS,
    )


def test_untrusted_origin_is_rejected():
    assert not is_trusted_origin(
        "https://untrusted.example",
        settings.TRUSTED_ORIGINS,
    )


def test_missing_origin_is_rejected():
    assert not is_trusted_origin(
        None,
        settings.TRUSTED_ORIGINS,
    )


def test_malformed_origin_is_rejected():
    assert not is_trusted_origin(
        "not-an-origin",
        settings.TRUSTED_ORIGINS,
    )


def test_registration_rejects_untrusted_origin(client):
    response = client.post(
        "/api/auth/register",
        headers={
            "Origin": "https://untrusted.example",
        },
        json={
            "full_name": "Untrusted User",
            "email": "untrusted@example.com",
            "password": "Aether-Untrusted-2026!",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Request origin is not trusted."
    )


def test_registration_rejects_missing_origin(client):
    response = client.post(
        "/api/auth/register",
        headers={
            "Origin": "",
        },
        json={
            "full_name": "Missing Origin User",
            "email": "missing.origin@example.com",
            "password": "Aether-Missing-Origin-2026!",
        },
    )

    assert response.status_code == 403


def test_read_only_endpoint_does_not_require_origin(client):
    response = client.get(
        "/api/auth/me",
        headers={
            "Origin": "",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required."