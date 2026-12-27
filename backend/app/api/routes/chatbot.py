from typing import List, Optional
from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import (
    get_current_user,
    get_db,
    get_optional_current_user,
    rate_limit_chatbot,
)
from app.models.user import User
from app.schemas.chatbot import (
    ChatConversationDetail,
    ChatbotMessageRequest,
    ChatbotMessageResponse,
)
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
    x_chat_session: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    return await ai_service.process_chat(
        request_data, current_user=current_user, header_session_id=x_chat_session
    )


@router.post(
    "/query",
    response_model=ChatbotMessageResponse,
    dependencies=[Depends(rate_limit_chatbot)],
    summary="Citizen AI query endpoint",
)
async def query_chatbot(
    request_data: ChatbotMessageRequest,
    x_chat_session: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    return await ai_service.process_chat(
        request_data, current_user=current_user, header_session_id=x_chat_session
    )


@router.get(
    "/conversations",
    response_model=List[ChatConversationDetail],
    summary="List authenticated citizen's own chat conversations",
)
async def list_my_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    return await ai_service.list_conversations(current_user)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ChatConversationDetail,
    summary="Get a single conversation owned by current user or valid guest session",
)
async def get_conversation_detail(
    conversation_id: str,
    x_chat_session: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    return await ai_service.get_conversation(
        conversation_id=conversation_id,
        current_user=current_user,
        raw_session_id=x_chat_session,
    )


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a conversation owned by current user or valid guest session",
)
async def delete_conversation(
    conversation_id: str,
    x_chat_session: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    ai_service = AIService(db)
    await ai_service.delete_conversation(
        conversation_id=conversation_id,
        current_user=current_user,
        raw_session_id=x_chat_session,
    )
    return {"status": "success", "message": "Conversation deleted."}
