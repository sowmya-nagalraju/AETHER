
def test_login_email_pair_limit_returns_429(
    client,
    rate_limit_client_identifier,
    rate_limit_record_cleanup,
):
    email = "rate-limit-pair@example.com"
    identifier = rate_limit_client_identifier

    rate_limit_record_cleanup("login_ip", identifier)
    rate_limit_record_cleanup(
        "login_identifier",
        f"{identifier}:{email}",
    )

    payload = {
        "email": email,
        "password": "Wrong-Password-2026!",
    }

    for _ in range(5):
        response = client.post("/api/auth/login", json=payload)
        assert response.status_code == 401

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_login_ip_limit_returns_429(
    client,
    rate_limit_client_identifier,
    rate_limit_record_cleanup,
):
    identifier = rate_limit_client_identifier

    rate_limit_record_cleanup("login_ip", identifier)

    for email_index in range(4):
        email = f"rate-limit-ip-{email_index}@example.com"

        rate_limit_record_cleanup(
            "login_identifier",
            f"{identifier}:{email}",
        )

        payload = {
            "email": email,
            "password": "Wrong-Password-2026!",
        }

        for _ in range(5):
            response = client.post("/api/auth/login", json=payload)
            assert response.status_code == 401

    response = client.post(
        "/api/auth/login",
        json={
            "email": "rate-limit-ip-final@example.com",
            "password": "Wrong-Password-2026!",
        },
    )

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_registration_ip_limit_returns_429(
    client,
    rate_limit_client_identifier,
    rate_limit_record_cleanup,
):
    identifier = rate_limit_client_identifier

    rate_limit_record_cleanup(
        "registration_ip",
        identifier,
    )

    for index in range(3):
        response = client.post(
            "/api/auth/register",
            json={
                "full_name": f"Rate Limit User {index}",
                "email": f"rate-limit-{identifier}-{index}@example.com",
                "password": "Aether-Rate-Limit-2026!",
            },
        )

        assert response.status_code == 201

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Blocked Rate Limit User",
            "email": f"rate-limit-{identifier}-blocked@example.com",
            "password": "Aether-Rate-Limit-2026!",
        },
    )

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
