from typing import List, Optional
from pydantic import Field
from app.schemas.common import CamelModel


class UserProfileUpdate(CamelModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    phone: Optional[str] = None
    state: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)


class SaveServiceRequest(CamelModel):
    service_id: str


class SavedServicesResponse(CamelModel):
    saved_service_ids: List[str]
