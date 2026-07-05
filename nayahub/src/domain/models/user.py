from uuid import UUID
from typing import Optional
from pydantic import BaseModel


class UserInToken(BaseModel):
    id: UUID
    role: str
    name: str
    email: str


class UserOut(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    avatar_url: Optional[str] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
