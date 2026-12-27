from datetime import datetime
from typing import List, Optional
from pydantic import Field
from app.schemas.common import CamelModel


class ApplicationStepSchema(CamelModel):
    step_number: int
    title: str
    description: str


class FAQSchema(CamelModel):
    question: str
    answer: str


class ServiceBase(CamelModel):
    title: str = Field(..., min_length=2, max_length=255)
    code: str = Field(..., min_length=2, max_length=64)
    category: str = Field(..., min_length=2, max_length=64)
    short_description: str
    full_description: str
    eligibility: List[str] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list)
    required_documents_count: int = 0
    processing_time: str
    fee: str
    official_portal_url: str
    official_portal_name: str
    icon_name: str = "FileText"
    is_popular: Optional[bool] = False
    is_active: Optional[bool] = True


class ServiceCreate(ServiceBase):
    id: Optional[str] = None
    steps: List[ApplicationStepSchema] = Field(default_factory=list)
    faqs: List[FAQSchema] = Field(default_factory=list)


class ServiceUpdate(CamelModel):
    title: Optional[str] = None
    code: Optional[str] = None
    category: Optional[str] = None
    short_description: Optional[str] = None
    full_description: Optional[str] = None
    eligibility: Optional[List[str]] = None
    required_documents: Optional[List[str]] = None
    required_documents_count: Optional[int] = None
    processing_time: Optional[str] = None
    fee: Optional[str] = None
    official_portal_url: Optional[str] = None
    official_portal_name: Optional[str] = None
    icon_name: Optional[str] = None
    is_popular: Optional[bool] = None
    is_active: Optional[bool] = None
    steps: Optional[List[ApplicationStepSchema]] = None
    faqs: Optional[List[FAQSchema]] = None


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
