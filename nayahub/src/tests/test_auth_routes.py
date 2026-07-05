from uuid import uuid4
from unittest.mock import AsyncMock
import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.adapters.input.auth_routes import get_auth_storage
from src.core.security import hash_password, create_access_token

FAKE_USER = {
    "id": uuid4(),
    "name": "Test User",
    "email": "test@example.com",
    "role": "citizen",
    "avatar_url": None,
}


def _mock_storage(existing_user=None):
    m = AsyncMock()
    m.get_user_by_email.return_value = existing_user
    m.create_user.return_value = FAKE_USER
    return m


def test_register_new_user(app_client):
    app.dependency_overrides[get_auth_storage] = lambda: _mock_storage(existing_user=None)
    resp = app_client.post("/api/v1/auth/register", json={
        "email": "test@example.com", "name": "Test User",
        "password": "password123", "role": "citizen",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    body = resp.json()
    assert "access_token" in body
    assert body["user"]["email"] == "test@example.com"


def test_register_duplicate_email_returns_409(app_client):
    app.dependency_overrides[get_auth_storage] = lambda: _mock_storage(existing_user=FAKE_USER)
    resp = app_client.post("/api/v1/auth/register", json={
        "email": "test@example.com", "name": "Test User",
        "password": "password123", "role": "citizen",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 409


def test_register_invalid_role_returns_422(app_client):
    app.dependency_overrides[get_auth_storage] = lambda: _mock_storage(existing_user=None)
    resp = app_client.post("/api/v1/auth/register", json={
        "email": "test@example.com", "name": "Test User",
        "password": "password123", "role": "admin",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 422


def test_login_success(app_client):
    user_with_hash = {**FAKE_USER, "password_hash": hash_password("password123")}
    app.dependency_overrides[get_auth_storage] = lambda: _mock_storage(existing_user=user_with_hash)
    resp = app_client.post("/api/v1/auth/login", json={
        "email": "test@example.com", "password": "password123",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password_returns_401(app_client):
    user_with_hash = {**FAKE_USER, "password_hash": hash_password("correct")}
    app.dependency_overrides[get_auth_storage] = lambda: _mock_storage(existing_user=user_with_hash)
    resp = app_client.post("/api/v1/auth/login", json={
        "email": "test@example.com", "password": "wrong",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 401


def test_login_unknown_email_returns_401(app_client):
    app.dependency_overrides[get_auth_storage] = lambda: _mock_storage(existing_user=None)
    resp = app_client.post("/api/v1/auth/login", json={
        "email": "nobody@example.com", "password": "anything",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 401


def test_me_returns_user_from_token(app_client):
    token = create_access_token(FAKE_USER["id"], "citizen", "Test User", "test@example.com")
    resp = app_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "citizen"
    assert body["name"] == "Test User"
    assert body["email"] == "test@example.com"


def test_me_without_token_returns_401_or_403(app_client):
    resp = app_client.get("/api/v1/auth/me")
    assert resp.status_code in (401, 403)


def test_google_signin_not_configured_returns_501(app_client):
    resp = app_client.post("/api/v1/auth/google", json={"id_token": "fake-google-token"})
    assert resp.status_code == 501
