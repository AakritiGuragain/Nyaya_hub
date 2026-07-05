from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from src.adapters.output.postgres_storage_adapter import PostgresStorageAdapter
from src.core.config import settings
from src.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from src.domain.models.user import AuthResponse, UserInToken, UserOut

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


def get_auth_storage(request: Request) -> PostgresStorageAdapter:
    return PostgresStorageAdapter(request.app.state.db_pool)


class RegisterRequest(BaseModel):
    email: str
    name: str
    password: str
    role: str


class LoginRequest(BaseModel):
    email: str
    password: str


class GoogleSignInRequest(BaseModel):
    id_token: str


def _build_auth_response(user: dict) -> AuthResponse:
    token = create_access_token(user["id"], user["role"], user["name"], user["email"])
    return AuthResponse(
        access_token=token,
        user=UserOut(
            id=user["id"],
            name=user["name"],
            email=user["email"],
            role=user["role"],
            avatar_url=user.get("avatar_url"),
        ),
    )


@router.post("/register", response_model=AuthResponse)
async def register(
    body: RegisterRequest,
    storage: PostgresStorageAdapter = Depends(get_auth_storage),
):
    if body.role not in ("citizen", "lawyer"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Role must be 'citizen' or 'lawyer'",
        )
    if await storage.get_user_by_email(body.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    hashed = hash_password(body.password)
    user = await storage.create_user(body.name, body.email, hashed, body.role)
    return _build_auth_response(user)


@router.post("/login", response_model=AuthResponse)
async def login(
    body: LoginRequest,
    storage: PostgresStorageAdapter = Depends(get_auth_storage),
):
    user = await storage.get_user_by_email(body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return _build_auth_response(user)


@router.post("/google", response_model=AuthResponse)
async def google_signin(
    body: GoogleSignInRequest,
    storage: PostgresStorageAdapter = Depends(get_auth_storage),
):
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google Sign-In not configured. Add GOOGLE_CLIENT_ID to .env.",
        )
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
        idinfo = id_token.verify_oauth2_token(
            body.id_token,
            google_requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )
    user = await storage.upsert_google_user(
        google_id=idinfo["sub"],
        email=idinfo["email"],
        name=idinfo.get("name", idinfo["email"]),
        avatar_url=idinfo.get("picture"),
    )
    return _build_auth_response(user)


@router.get("/me", response_model=UserOut)
async def me(current_user: UserInToken = Depends(get_current_user)):
    return UserOut(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
    )
