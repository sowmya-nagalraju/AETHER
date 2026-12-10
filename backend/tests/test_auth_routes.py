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