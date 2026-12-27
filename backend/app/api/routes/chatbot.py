from typing import Optional
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_optional_current_user, rate_limit_chatbot
from app.models.user import User
from app.schemas.chatbot import ChatbotMessageRequest, ChatbotMessageResponse
from app.services.ai_service import AIService

router = APIRouter(prefix="/chatbot", tags=["AI Chatbot"])


@router.post(
    "/message",
    response_model=ChatbotMessageResponse,
    dependencies=[Depends(rate_limit_chatbot)],
    summary="Citizen AI assistance conversation message endpoint",
)
async def send_chatbot_message(
    request_data: ChatbotMessageRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    return await ai_service.process_chat(request_data, current_user=current_user)


@router.post(
    "/query",
    response_model=ChatbotMessageResponse,
    dependencies=[Depends(rate_limit_chatbot)],
    summary="Citizen AI query endpoint (Frontend compatible alias)",
)
async def query_chatbot(
    request_data: ChatbotMessageRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    return await ai_service.process_chat(request_data, current_user=current_user)
