from datetime import datetime
from typing import List, Optional
from pydantic import Field
from app.schemas.common import CamelModel


class CenterBase(CamelModel):
    name: str = Field(..., min_length=2, max_length=255)
    type: str = Field(..., pattern="^(csc|aadhaar|passport|taluk|eseva)$")
    address: str = Field(..., min_length=2, max_length=512)
    city: str = Field(..., min_length=2, max_length=128)
    state: str = Field(..., min_length=2, max_length=128)
    pincode: str = Field(..., min_length=4, max_length=32)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    phone: str = Field(..., min_length=4, max_length=64)
    email: Optional[str] = Field(default=None, max_length=128)
    opening_hours: str = Field(..., min_length=2, max_length=128)
    working_days: str = Field(..., min_length=2, max_length=128)
    services_offered: List[str] = Field(default_factory=list)
    is_active: Optional[bool] = True


class CenterCreate(CenterBase):
    id: Optional[str] = None


class CenterUpdate(CamelModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    type: Optional[str] = Field(default=None, pattern="^(csc|aadhaar|passport|taluk|eseva)$")
    address: Optional[str] = Field(default=None, min_length=2, max_length=512)
    city: Optional[str] = Field(default=None, min_length=2, max_length=128)
    state: Optional[str] = Field(default=None, min_length=2, max_length=128)
    pincode: Optional[str] = Field(default=None, min_length=4, max_length=32)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    phone: Optional[str] = Field(default=None, min_length=4, max_length=64)
    email: Optional[str] = Field(default=None, max_length=128)
    opening_hours: Optional[str] = Field(default=None, min_length=2, max_length=128)
    working_days: Optional[str] = Field(default=None, min_length=2, max_length=128)
    services_offered: Optional[List[str]] = None
    is_active: Optional[bool] = None


class CenterResponse(CenterBase):
    id: str
    distance_km: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
