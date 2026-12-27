from datetime import datetime
from typing import List, Optional
from pydantic import Field
from app.schemas.common import CamelModel


class CenterBase(CamelModel):
    name: str = Field(..., min_length=2, max_length=255)
    type: str = Field(..., min_length=2, max_length=64)  # 'csc' | 'aadhaar' | 'passport' | 'taluk' | 'eseva'
    address: str
    city: str
    state: str
    pincode: str
    lat: float
    lng: float
    phone: str
    email: Optional[str] = None
    opening_hours: str
    working_days: str
    services_offered: List[str] = Field(default_factory=list)
    is_active: Optional[bool] = True


class CenterCreate(CenterBase):
    id: Optional[str] = None


class CenterUpdate(CamelModel):
    name: Optional[str] = None
    type: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    opening_hours: Optional[str] = None
    working_days: Optional[str] = None
    services_offered: Optional[List[str]] = None
    is_active: Optional[bool] = None


class CenterResponse(CenterBase):
    id: str
    distance_km: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
