from typing import Any, List, Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.chat import ChatConversation, ChatMessage
from app.repositories.base import BaseRepository


class ChatRepository(BaseRepository[ChatConversation]):
    def __init__(self, db: AsyncSession):
        super().__init__(ChatConversation, db)

    async def get_or_create_conversation(
        self,
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        language: str = "en",
    ) -> ChatConversation:
        if conversation_id:
            stmt = (
                select(ChatConversation)
                .where(ChatConversation.id == conversation_id)
                .options(selectinload(ChatConversation.messages))
            )
            result = await self.db.execute(stmt)
            conv = result.scalars().first()
            if conv:
                if conv.language != language:
                    conv.language = language
                    await self.db.commit()
                return conv

        # Create new conversation
        conv = ChatConversation(user_id=user_id, language=language)
        self.db.add(conv)
        await self.db.commit()
        await self.db.refresh(conv)
        return conv

    async def add_message(
        self,
        conversation_id: str,
        sender: str,
        content: str,
        language: str = "en",
        sources: Optional[List[Any]] = None,
        suggested_actions: Optional[List[Any]] = None,
        disclaimer: Optional[str] = None,
    ) -> ChatMessage:
        msg = ChatMessage(
            conversation_id=conversation_id,
            sender=sender,
            content=content,
            language=language,
            sources=sources or [],
            suggested_actions=suggested_actions or [],
            disclaimer=disclaimer,
        )
        self.db.add(msg)
        await self.db.commit()
        await self.db.refresh(msg)
        return msg

    async def get_conversation_messages(self, conversation_id: str, limit: int = 20) -> List[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        messages = list(result.scalars().all())
        messages.reverse()
        return messages

    async def count_messages(self) -> int:
        stmt = select(func.count(ChatMessage.id)).where(ChatMessage.sender == "user")
        result = await self.db.execute(stmt)
        return result.scalar() or 0
