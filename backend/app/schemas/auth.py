from datetime import datetime
from typing import List, Optional
from pydantic import EmailStr, Field
from app.schemas.common import CamelModel


class Token(CamelModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(CamelModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    type: Optional[str] = None
    exp: Optional[int] = None


class LoginRequest(CamelModel):
    email: EmailStr
    password: str = Field(..., min_length=4)


class RegisterRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=128)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Optional[str] = Field("citizen", pattern="^(citizen|admin)$")
    phone: Optional[str] = None
    state: Optional[str] = None


class RefreshRequest(CamelModel):
    refresh_token: str


class UserResponse(CamelModel):
    id: str
    name: str
    email: str
    role: str
    phone: Optional[str] = None
    state: Optional[str] = None
    saved_service_ids: List[str] = []
    created_at: datetime


class AuthResponse(CamelModel):
    user: UserResponse
    token: str
    refresh_token: Optional[str] = None
