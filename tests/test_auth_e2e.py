"""Auth: signup, login, JWT /me — security-relevant paths."""

from jose import jwt as jose_jwt

from app.config import settings
from app.routes.auth import ALGORITHM, SECRET_KEY


def test_signup_login_me_roundtrip(client):
    email = "newuser@example.com"
    body = {
        "full_name": "Test User",
        "email": email,
        "phone": "254712345678",
        "password": "securepass123",
    }
    r = client.post("/auth/signup", json=body)
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    assert token

    payload = jose_jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert payload["sub"] == email.lower()

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    data = me.json()
    assert data["email"] == email.lower()
    assert data["role"] == "farmer"
    assert data["phone"] == "254712345678"

    login = client.post(
        "/auth/login",
        json={"email": email, "password": "securepass123"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]


def test_signup_rejects_duplicate_email(client):
    body = {
        "full_name": "A",
        "email": "dup@example.com",
        "phone": "254712345670",
        "password": "securepass123",
    }
    assert client.post("/auth/signup", json=body).status_code == 200
    r2 = client.post(
        "/auth/signup",
        json={**body, "phone": "254712345671"},
    )
    assert r2.status_code == 400
    assert "email" in r2.json()["detail"].lower()


def test_signup_rejects_duplicate_phone(client):
    body = {
        "full_name": "A",
        "email": "a1@example.com",
        "phone": "254712345680",
        "password": "securepass123",
    }
    assert client.post("/auth/signup", json=body).status_code == 200
    r2 = client.post(
        "/auth/signup",
        json={
            **body,
            "email": "a2@example.com",
        },
    )
    assert r2.status_code == 400
    assert "phone" in r2.json()["detail"].lower()


def test_signup_rejects_short_password(client):
    r = client.post(
        "/auth/signup",
        json={
            "full_name": "A",
            "email": "short@example.com",
            "phone": "254712345682",
            "password": "short7",
        },
    )
    assert r.status_code == 422


def test_signup_rejects_invalid_phone(client):
    r = client.post(
        "/auth/signup",
        json={
            "full_name": "A",
            "email": "badphone@example.com",
            # Not 2547XXXXXXXX or 25411XXXXXXX (e.g. wrong trunk after 254).
            "phone": "254123456789",
            "password": "securepass123",
        },
    )
    assert r.status_code == 422


def test_login_rejects_wrong_password(client):
    client.post(
        "/auth/signup",
        json={
            "full_name": "A",
            "email": "loginfail@example.com",
            "phone": "254712345683",
            "password": "securepass123",
        },
    )
    r = client.post(
        "/auth/login",
        json={"email": "loginfail@example.com", "password": "wrongpassword"},
    )
    assert r.status_code == 401


def test_me_without_token(client):
    r = client.get("/auth/me")
    assert r.status_code == 401


def test_jwt_uses_config_secret_not_admin_token():
    assert SECRET_KEY == settings.jwt_secret_key
