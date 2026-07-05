from uuid import uuid4
from datetime import datetime, timedelta, timezone
import pytest
from fastapi import HTTPException
from jose import jwt

from src.core.security import hash_password, verify_password, create_access_token, verify_token


def test_password_hash_roundtrip():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed)


def test_wrong_password_fails():
    hashed = hash_password("correct")
    assert not verify_password("wrong", hashed)


def test_create_and_verify_token():
    uid = uuid4()
    token = create_access_token(uid, "citizen", "Aakriti", "a@b.com")
    payload = verify_token(token)
    assert payload.id == uid
    assert payload.role == "citizen"
    assert payload.name == "Aakriti"
    assert payload.email == "a@b.com"


def test_invalid_token_raises_401():
    with pytest.raises(HTTPException) as exc_info:
        verify_token("not.a.valid.token")
    assert exc_info.value.status_code == 401


def test_expired_token_raises_401():
    expired_payload = {
        "sub": str(uuid4()),
        "role": "citizen",
        "name": "Test",
        "email": "t@t.com",
        "exp": datetime.now(timezone.utc) - timedelta(days=1),
    }
    expired_token = jwt.encode(expired_payload, "dev-secret-change-in-production", algorithm="HS256")
    with pytest.raises(HTTPException) as exc_info:
        verify_token(expired_token)
    assert exc_info.value.status_code == 401
