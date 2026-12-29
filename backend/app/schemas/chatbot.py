import math
from datetime import datetime
from typing import Any, List, Optional
from pydantic import Field, model_validator
from app.schemas.center import CenterResponse
from app.schemas.common import CamelModel


class SuggestedAction(CamelModel):
    label: str
    link: Optional[str] = None
    action: Optional[str] = None


class ChatbotMessageRequest(CamelModel):
    message: Optional[str] = Field(default=None, max_length=2000)
    query: Optional[str] = Field(default=None, max_length=2000)
    language: str = Field(default="en", pattern="^(en|ta|te|hi)$")
    conversation_id: Optional[str] = Field(default=None, max_length=64)
    session_id: Optional[str] = Field(default=None, max_length=128)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    radius_km: float = Field(default=50.0, ge=1.0, le=500.0)
    location_query: Optional[str] = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def validate_content(self) -> "ChatbotMessageRequest":
        text = (self.message or self.query or "").strip()
        if not text:
            raise ValueError("Either 'message' or 'query' must be non-empty.")
        self.message = text

        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both 'latitude' and 'longitude' must be provided together.")
        if self.latitude is not None and self.longitude is not None:
            if not math.isfinite(self.latitude) or not math.isfinite(self.longitude):
                raise ValueError("Coordinates must be finite numbers.")
        if self.location_query is not None:
            cleaned_loc = self.location_query.strip()
            self.location_query = cleaned_loc or None
        return self


class ChatbotMessageResponse(CamelModel):
    answer: str
    language: str
    sources: List[Any] = Field(default_factory=list)
    disclaimer: str = "Verify current requirements on the official government portal."
    conversation_id: str
    session_id: Optional[str] = None
    suggested_actions: List[SuggestedAction] = Field(default_factory=list)
    nearby_centers: List[CenterResponse] = Field(default_factory=list)
    location_status: Optional[str] = None
    source: Optional[str] = None
    provider_used: Optional[str] = None
    key_slot_used: Optional[str] = None
    model_used: Optional[str] = None
    fallback_used: bool = False


class ChatMessageItem(CamelModel):
    id: str
    sender: str
    content: str
    language: str
    sources: List[Any] = Field(default_factory=list)
    suggested_actions: List[SuggestedAction] = Field(default_factory=list)
    disclaimer: Optional[str] = None
    created_at: datetime


class ChatConversationDetail(CamelModel):
    id: str
    language: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageItem] = Field(default_factory=list)
