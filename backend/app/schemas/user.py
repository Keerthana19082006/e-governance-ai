from typing import List, Optional
from pydantic import Field, field_validator
from app.core.security import validate_password_strength
from app.schemas.common import CamelModel


class UserProfileUpdate(CamelModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    phone: Optional[str] = Field(None, max_length=32)
    state: Optional[str] = Field(None, max_length=128)
    password: Optional[str] = Field(None, min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def check_password_complexity(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return validate_password_strength(v)


class SaveServiceRequest(CamelModel):
    service_id: str


class SavedServicesResponse(CamelModel):
    saved_service_ids: List[str]
