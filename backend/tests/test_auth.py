
import pytest

import app.api.auth as auth_module
import app.core.rate_limiter as rate_limiter_module
from redis.exceptions import RedisError

from fastapi.testclient import TestClient
# from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import engine, get_db
from app.main import app
from app.models import User

from sqlalchemy import select


@pytest.fixture(scope="module")
def auth_client():
    # One outer transaction shared across all requests in this test module.
    connection = engine.connect()
    transaction = connection.begin()

    def override_get_db():
        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)

        # Roll back all test registrations after the module finishes.
        transaction.rollback()
        connection.close()


def test_register_user(auth_client):
    response = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "auth-test@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "auth-test@example.com"
    assert isinstance(data["id"], int)
    assert data["is_active"] is True
    assert "hashed_password" not in data
    assert "password" not in data


def test_duplicate_registration_rejected(auth_client):
    first = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicate-test@example.com",
            "password": "StrongPass123",
        },
    )

    assert first.status_code == 201

    second = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "DUPLICATE-TEST@example.com",
            "password": "AnotherPass123",
        },
    )

    assert second.status_code == 409


def test_login_success(auth_client):
    registration = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "login-test@example.com",
            "password": "StrongPass123",
        },
    )

    assert registration.status_code == 201

    response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "LOGIN-TEST@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 20
    assert data["expires_in"] == 1800


def test_login_wrong_password_rejected(auth_client):
    auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrong-password@example.com",
            "password": "StrongPass123",
        },
    )

    response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrong-password@example.com",
            "password": "WrongPass123",
        },
    )

    assert response.status_code == 401


def test_current_user_requires_authentication(auth_client):
    response = auth_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_current_user_with_valid_token(auth_client):
    auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "current-user@example.com",
            "password": "StrongPass123",
        },
    )

    login = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "current-user@example.com",
            "password": "StrongPass123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "current-user@example.com"
    assert "hashed_password" not in response.json()


def test_invalid_token_rejected(auth_client):
    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401



def test_registration_rate_limit(auth_client):
    """The sixth registration attempt from one IP is rejected."""

    for index in range(5):
        response = auth_client.post(
            "/api/v1/auth/register",
            json={
                "email": f"rate-register-{index}@example.com",
                "password": "StrongPass123",
            },
        )
        assert response.status_code == 201

    response = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "rate-register-sixth@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_login_rate_limit(auth_client):
    """The sixth failed login attempt for one IP/email pair is rejected."""

    payload = {
        "email": "rate-login@example.com",
        "password": "WrongPass123",
    }

    for _ in range(5):
        response = auth_client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401

    response = auth_client.post("/api/v1/auth/login", json=payload)

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_successful_login_resets_rate_limit(auth_client):
    """A successful login clears previous failed login attempts."""

    email = "rate-reset@example.com"

    registration = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )
    assert registration.status_code == 201

    login_url = "/api/v1/auth/login"

    wrong_payload = {
        "email": email,
        "password": "WrongPass123",
    }

    # Four failed attempts.
    for _ in range(4):
        response = auth_client.post(login_url, json=wrong_payload)
        assert response.status_code == 401

    # Successful login must reset the counter.
    success = auth_client.post(
        login_url,
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )
    assert success.status_code == 200

    # Five more failed attempts should now be allowed.
    for _ in range(5):
        response = auth_client.post(login_url, json=wrong_payload)
        assert response.status_code == 401

    # The sixth failed attempt after reset must be blocked.
    blocked = auth_client.post(login_url, json=wrong_payload)
    assert blocked.status_code == 429


def test_login_rate_limit_uses_ip_and_email(
    auth_client,
    monkeypatch,
):
    """Different IP/email combinations have independent counters."""

    monkeypatch.setattr(
        auth_module,
        "_get_client_ip",
        lambda request: "192.0.2.10",
    )

    first_email = "first-rate-user@example.com"

    payload = {
        "email": first_email,
        "password": "WrongPass123",
    }

    # Exhaust the first IP/email combination.
    for _ in range(5):
        response = auth_client.post(
            "/api/v1/auth/login",
            json=payload,
        )
        assert response.status_code == 401

    blocked = auth_client.post(
        "/api/v1/auth/login",
        json=payload,
    )
    assert blocked.status_code == 429

    # Same IP, different email: independent counter.
    different_email = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "second-rate-user@example.com",
            "password": "WrongPass123",
        },
    )
    assert different_email.status_code == 401

    # Different IP, same email: independent counter.
    monkeypatch.setattr(
        auth_module,
        "_get_client_ip",
        lambda request: "192.0.2.11",
    )

    different_ip = auth_client.post(
        "/api/v1/auth/login",
        json=payload,
    )
    assert different_ip.status_code == 401


@pytest.mark.parametrize(
    "endpoint,payload",
    [
        (
            "/api/v1/auth/register",
            {
                "email": "redis-failure-register@example.com",
                "password": "StrongPass123",
            },
        ),
        (
            "/api/v1/auth/login",
            {
                "email": "redis-failure-login@example.com",
                "password": "StrongPass123",
            },
        ),
    ],
)

def test_auth_returns_503_when_redis_is_unavailable(
    auth_client,
    monkeypatch,
    endpoint,
    payload,
):
    """Authentication endpoints fail safely when Redis is unavailable."""

    def raise_redis_error(*args, **kwargs):
        raise RedisError("Simulated Redis connection failure")

    monkeypatch.setattr(
        rate_limiter_module.redis_client,
        "eval",
        raise_redis_error,
    )

    response = auth_client.post(endpoint, json=payload)

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Authentication service temporarily unavailable."
    )



def test_login_ip_wide_rate_limit(auth_client):
    """Different email addresses share the same IP-wide login limit."""

    for index in range(60):
        response = auth_client.post(
            "/api/v1/auth/login",
            json={
                "email": f"rotating-email-{index}@example.com",
                "password": "WrongPass123",
            },
        )

        assert response.status_code == 401

    # The 61st attempt must be blocked, even with a new email.
    response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "another-new-email@example.com",
            "password": "WrongPass123",
        },
    )

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_inactive_user_token_rejected(auth_client):
    """A previously issued token must not authenticate an inactive user."""

    email = "inactive-user@example.com"
    password = "StrongPass123"

    # Register the user.
    registration = auth_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert registration.status_code == 201

    # Obtain a valid access token.
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Reuse the existing test database transaction.
    db_dependency = app.dependency_overrides[get_db]
    db_generator = db_dependency()
    db = next(db_generator)

    try:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        assert user is not None

        user.is_active = False
        db.commit()

    finally:
        db_generator.close()

    # The previously issued token must now be rejected.
    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401