from datetime import datetime
from typing import List, Optional
from pydantic import Field
from app.schemas.common import CamelModel


class DocumentBase(CamelModel):
    name: str = Field(..., min_length=2, max_length=255)
    category: str = Field(..., min_length=2, max_length=64)
    description: str = Field(..., min_length=2)
    acceptable_proofs: List[str] = Field(default_factory=list)
    instructions: str = ""
    services: List[str] = Field(default_factory=list)
    service_ids: List[str] = Field(default_factory=list)
    is_active: Optional[bool] = True


class DocumentCreate(DocumentBase):
    id: Optional[str] = None


class DocumentUpdate(CamelModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    category: Optional[str] = Field(default=None, min_length=2, max_length=64)
    description: Optional[str] = None
    acceptable_proofs: Optional[List[str]] = None
    instructions: Optional[str] = None
    services: Optional[List[str]] = None
    service_ids: Optional[List[str]] = None
    is_active: Optional[bool] = None


class DocumentResponse(DocumentBase):
    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
