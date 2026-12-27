from typing import Any, List, Optional
from pydantic import Field, model_validator
from app.schemas.common import CamelModel


class SuggestedAction(CamelModel):
    label: str
    link: Optional[str] = None
    action: Optional[str] = None


class ChatbotMessageRequest(CamelModel):
    message: Optional[str] = None
    query: Optional[str] = None
    language: str = Field(default="en", pattern="^(en|ta|te|hi)$")
    conversation_id: Optional[str] = None

    @model_validator(mode="after")
    def validate_content(self) -> "ChatbotMessageRequest":
        if not self.message and not self.query:
            raise ValueError("Either 'message' or 'query' must be provided.")
        if not self.message and self.query:
            self.message = self.query
        return self


class ChatbotMessageResponse(CamelModel):
    answer: str
    language: str
    sources: List[Any] = Field(default_factory=list)
    disclaimer: str = "Verify current requirements on the official government portal."
    conversation_id: str
    suggested_actions: List[SuggestedAction] = Field(default_factory=list)
    source: Optional[str] = None
