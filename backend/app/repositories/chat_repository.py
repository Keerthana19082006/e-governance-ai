import hmac
from collections import defaultdict
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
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
        guest_session_hash: Optional[str] = None,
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
            if not conv:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found.",
                )

            # Enforce strict tenant/session ownership (prevents IDOR)
            if conv.user_id is not None:
                if not user_id or conv.user_id != user_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access forbidden: You do not own this conversation.",
                    )
            else:
                if (
                    not conv.guest_session_hash
                    or not guest_session_hash
                    or not hmac.compare_digest(conv.guest_session_hash, guest_session_hash)
                ):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access forbidden: Invalid guest conversation session.",
                    )

            if conv.language != language:
                conv.language = language
                await self.db.flush()
            return conv

        conv = ChatConversation(
            user_id=user_id,
            guest_session_hash=guest_session_hash if user_id is None else None,
            language=language,
        )
        self.db.add(conv)
        await self.db.flush()
        await self.db.refresh(conv)
        return conv

    async def get_conversation_for_owner(
        self,
        conversation_id: str,
        user_id: Optional[str],
        guest_session_hash: Optional[str] = None,
    ) -> ChatConversation:
        stmt = (
            select(ChatConversation)
            .where(ChatConversation.id == conversation_id)
            .options(selectinload(ChatConversation.messages))
        )
        result = await self.db.execute(stmt)
        conv = result.scalars().first()
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )

        if conv.user_id is not None:
            if not user_id or conv.user_id != user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access forbidden: You do not own this conversation.",
                )
        else:
            if (
                not conv.guest_session_hash
                or not guest_session_hash
                or not hmac.compare_digest(conv.guest_session_hash, guest_session_hash)
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access forbidden: Invalid conversation session.",
                )
        return conv

    async def list_user_conversations(
        self, user_id: str, skip: int = 0, limit: int = 20
    ) -> List[ChatConversation]:
        stmt = (
            select(ChatConversation)
            .where(ChatConversation.user_id == user_id)
            .options(selectinload(ChatConversation.messages))
            .order_by(ChatConversation.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def delete_conversation(self, conv: ChatConversation) -> None:
        await self.db.delete(conv)
        await self.db.flush()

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
        await self.db.flush()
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

    async def get_monthly_query_stats(self) -> List[Dict[str, Any]]:
        """Aggregate real user query & assistant resolution counts by YYYY-MM."""
        stmt = select(ChatMessage.created_at, ChatMessage.sender).order_by(ChatMessage.created_at.asc())
        result = await self.db.execute(stmt)
        buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"queries": 0, "resolved": 0})
        for created_at, sender in result.all():
            if created_at is None:
                continue
            label = created_at.strftime("%Y-%m")
            if sender == "user":
                buckets[label]["queries"] += 1
            elif sender == "assistant":
                buckets[label]["resolved"] += 1

        return [
            {"month": month, "queries": counts["queries"], "resolved": min(counts["resolved"], counts["queries"])}
            for month, counts in buckets.items()
        ][-6:]
