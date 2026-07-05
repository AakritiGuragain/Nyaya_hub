from uuid import uuid4
from src.domain.models.user import UserInToken, UserOut, AuthResponse


def test_user_in_token_fields():
    u = UserInToken(id=uuid4(), role="citizen", name="Aakriti", email="a@b.com")
    assert u.role == "citizen"
    assert u.name == "Aakriti"


def test_user_out_avatar_defaults_none():
    u = UserOut(id=uuid4(), name="Aakriti", email="a@b.com", role="lawyer")
    assert u.avatar_url is None


def test_auth_response_token_type():
    user = UserOut(id=uuid4(), name="Aakriti", email="a@b.com", role="citizen")
    r = AuthResponse(access_token="tok", user=user)
    assert r.token_type == "bearer"
