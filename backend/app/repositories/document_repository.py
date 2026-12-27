from typing import Any, Dict, List, Optional
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import DocumentItem
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[DocumentItem]):
    def __init__(self, db: AsyncSession):
        super().__init__(DocumentItem, db)

    async def get_by_id(self, doc_id: str) -> Optional[DocumentItem]:
        stmt = select(DocumentItem).where(DocumentItem.id == doc_id)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_all(
        self,
        active_only: bool = True,
        category: Optional[str] = None,
        query: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[DocumentItem]:
        stmt = select(DocumentItem)
        if active_only:
            stmt = stmt.where(DocumentItem.is_active == True)
        if category and category.lower() != "all":
            stmt = stmt.where(DocumentItem.category == category.lower().strip())
        if query:
            q = f"%{query.lower().strip()}%"
            stmt = stmt.where(
                or_(
                    func.lower(DocumentItem.name).like(q),
                    func.lower(DocumentItem.description).like(q),
                    func.lower(DocumentItem.instructions).like(q),
                )
            )

        stmt = stmt.order_by(DocumentItem.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_for_service(self, service_name_or_id: str) -> List[DocumentItem]:
        all_docs = await self.get_all(active_only=True)
        needle = service_name_or_id.lower().strip()
        matched = []
        for doc in all_docs:
            if any(needle in s.lower() or s.lower() in needle for s in doc.services):
                matched.append(doc)
        return matched

    async def create_document(self, doc_data: Dict[str, Any]) -> DocumentItem:
        doc = DocumentItem(**doc_data)
        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)
        return doc

    async def update_document(self, doc: DocumentItem, update_data: Dict[str, Any]) -> DocumentItem:
        for field, value in update_data.items():
            if value is not None and hasattr(doc, field):
                setattr(doc, field, value)
        await self.db.commit()
        await self.db.refresh(doc)
        return doc

    async def delete_document(self, doc_id: str) -> bool:
        doc = await self.get_by_id(doc_id)
        if not doc:
            return False
        await self.db.delete(doc)
        await self.db.commit()
        return True

    async def count_documents(self) -> int:
        stmt = select(func.count(DocumentItem.id))
        result = await self.db.execute(stmt)
        return result.scalar() or 0
