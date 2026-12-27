from datetime import datetime
from typing import List, Optional
from pydantic import Field, field_validator
from app.schemas.common import CamelModel


def _validate_http_url(url: str) -> str:
    cleaned = url.strip()
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError("Official portal URL must start with https:// or http://")
    return cleaned


class ApplicationStepSchema(CamelModel):
    step_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=2)


class FAQSchema(CamelModel):
    question: str = Field(..., min_length=2, max_length=512)
    answer: str = Field(..., min_length=2)


class ServiceBase(CamelModel):
    title: str = Field(..., min_length=2, max_length=255)
    code: str = Field(..., min_length=2, max_length=64)
    category: str = Field(..., min_length=2, max_length=64)
    short_description: str = Field(..., min_length=2)
    full_description: str = Field(..., min_length=2)
    eligibility: List[str] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list)
    required_documents_count: int = Field(default=0, ge=0)
    processing_time: str = Field(..., min_length=1, max_length=128)
    fee: str = Field(..., min_length=1, max_length=128)
    official_portal_url: str = Field(..., min_length=8, max_length=512)
    official_portal_name: str = Field(..., min_length=2, max_length=255)
    icon_name: str = "FileText"
    is_popular: Optional[bool] = False
    is_active: Optional[bool] = True

    @field_validator("official_portal_url")
    @classmethod
    def check_portal_url(cls, v: str) -> str:
        return _validate_http_url(v)


class ServiceCreate(ServiceBase):
    id: Optional[str] = None
    steps: List[ApplicationStepSchema] = Field(default_factory=list)
    faqs: List[FAQSchema] = Field(default_factory=list)


class ServiceUpdate(CamelModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    code: Optional[str] = Field(default=None, min_length=2, max_length=64)
    category: Optional[str] = Field(default=None, min_length=2, max_length=64)
    short_description: Optional[str] = None
    full_description: Optional[str] = None
    eligibility: Optional[List[str]] = None
    required_documents: Optional[List[str]] = None
    required_documents_count: Optional[int] = Field(default=None, ge=0)
    processing_time: Optional[str] = None
    fee: Optional[str] = None
    official_portal_url: Optional[str] = None
    official_portal_name: Optional[str] = None
    icon_name: Optional[str] = None
    is_popular: Optional[bool] = None
    is_active: Optional[bool] = None
    steps: Optional[List[ApplicationStepSchema]] = None
    faqs: Optional[List[FAQSchema]] = None

    @field_validator("official_portal_url")
    @classmethod
    def check_portal_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return _validate_http_url(v)


class ServiceResponse(ServiceBase):
    id: str
    steps: List[ApplicationStepSchema] = Field(default_factory=list)
    faqs: List[FAQSchema] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ServiceGuidanceResponse(CamelModel):
    service_id: str
    title: str
    eligibility: List[str]
    steps: List[ApplicationStepSchema]
    fee: str
    processing_time: str
    official_portal_url: str
    official_portal_name: str
    disclaimer: str
