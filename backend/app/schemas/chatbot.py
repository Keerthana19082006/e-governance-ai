from datetime import datetime
from typing import Any, List, Optional
from pydantic import Field, model_validator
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

    @model_validator(mode="after")
    def validate_content(self) -> "ChatbotMessageRequest":
        text = (self.message or self.query or "").strip()
        if not text:
            raise ValueError("Either 'message' or 'query' must be non-empty.")
        self.message = text
        return self


class ChatbotMessageResponse(CamelModel):
    answer: str
    language: str
    sources: List[Any] = Field(default_factory=list)
    disclaimer: str = "Verify current requirements on the official government portal."
    conversation_id: str
    session_id: Optional[str] = None
    suggested_actions: List[SuggestedAction] = Field(default_factory=list)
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
