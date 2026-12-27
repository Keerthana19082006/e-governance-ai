from datetime import datetime
from typing import Any, List, Optional
from pydantic import EmailStr, Field, field_validator, model_validator
from app.core.security import validate_password_strength
from app.schemas.common import CamelModel


class Token(CamelModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(CamelModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    type: Optional[str] = None
    jti: Optional[str] = None
    exp: Optional[int] = None


class LoginRequest(CamelModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RegisterRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=128)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=32)
    state: Optional[str] = Field(default=None, max_length=128)

    @field_validator("password")
    @classmethod
    def check_password_complexity(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="before")
    @classmethod
    def forbid_privileged_role_assignment(cls, data: Any) -> Any:
        if isinstance(data, dict) and "role" in data and data["role"] not in (None, "citizen"):
            raise ValueError("Self-assignment of administrative role is prohibited.")
        return data


class RefreshRequest(CamelModel):
    refresh_token: str = Field(..., min_length=10)


class LogoutRequest(CamelModel):
    refresh_token: Optional[str] = None
    revoke_all: bool = False


class ForgotPasswordRequest(CamelModel):
    email: EmailStr


class SupabaseSyncRequest(CamelModel):
    name: Optional[str] = Field(default=None, max_length=128)
    state: Optional[str] = Field(default=None, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=32)


class UserResponse(CamelModel):
    id: str
    name: str
    email: str
    role: str
    auth_provider: str = "email"
    avatar_url: Optional[str] = None
    phone: Optional[str] = None
    state: Optional[str] = None
    is_active: bool = True
    saved_service_ids: List[str] = Field(default_factory=list)
    last_login_at: Optional[datetime] = None
    created_at: datetime


class AuthResponse(CamelModel):
    user: UserResponse
    token: str
    refresh_token: Optional[str] = None
