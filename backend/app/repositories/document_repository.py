from typing import Any, Dict, List, Optional
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.document import DocumentItem
from app.models.service import GovernmentService, ServiceDocument
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[DocumentItem]):
    def __init__(self, db: AsyncSession):
        super().__init__(DocumentItem, db)

    async def get_by_id(self, doc_id: str) -> Optional[DocumentItem]:
        stmt = (
            select(DocumentItem)
            .where(DocumentItem.id == doc_id)
            .options(selectinload(DocumentItem.service_links))
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_all(
        self,
        active_only: bool = True,
        category: Optional[str] = None,
        query: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
        queries: Optional[List[str]] = None,
    ) -> List[DocumentItem]:
        stmt = select(DocumentItem).options(selectinload(DocumentItem.service_links))
        if active_only:
            stmt = stmt.where(DocumentItem.is_active == True)
        if category and category.lower() != "all":
            stmt = stmt.where(DocumentItem.category == category.lower().strip())

        terms: List[str] = []
        if query and query.strip():
            terms.append(query.lower().strip())
        if queries:
            terms.extend(t.lower().strip() for t in queries if t and t.strip())

        if terms:
            clauses = []
            for term in terms:
                q = f"%{term}%"
                clauses.extend(
                    [
                        func.lower(DocumentItem.name).like(q),
                        func.lower(DocumentItem.description).like(q),
                        func.lower(DocumentItem.instructions).like(q),
                    ]
                )
            stmt = stmt.where(or_(*clauses))

        stmt = stmt.order_by(DocumentItem.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_for_service(
        self, service_id: str, service_title: Optional[str] = None
    ) -> List[DocumentItem]:
        # Primary normalized relational lookup via service_documents join table
        stmt = (
            select(DocumentItem)
            .join(ServiceDocument, ServiceDocument.document_id == DocumentItem.id)
            .where(
                ServiceDocument.service_id == service_id,
                DocumentItem.is_active == True,
            )
            .options(selectinload(DocumentItem.service_links))
            .order_by(DocumentItem.name.asc())
        )
        result = await self.db.execute(stmt)
        linked_docs = list(result.scalars().all())
        if linked_docs:
            return linked_docs

        # Fallback for legacy documents tagged only by service title JSON list
        needle = (service_title or service_id).lower().strip()
        all_docs = await self.get_all(active_only=True, limit=200)
        return [
            doc
            for doc in all_docs
            if any(needle in s.lower() or s.lower() in needle for s in (doc.services or []))
        ]

    async def sync_service_links(
        self,
        doc: DocumentItem,
        service_ids: Optional[List[str]] = None,
        service_titles: Optional[List[str]] = None,
    ) -> None:
        all_services_res = await self.db.execute(select(GovernmentService))
        all_services = list(all_services_res.scalars().all())

        target_ids = set(service_ids or [])
        if service_titles:
            for svc in all_services:
                svc_title_lower = svc.title.lower()
                if any(
                    t.lower() in svc_title_lower or svc_title_lower in t.lower()
                    for t in service_titles
                ):
                    target_ids.add(svc.id)

        valid_ids = sorted({svc.id for svc in all_services if svc.id in target_ids})
        await self.db.execute(
            delete(ServiceDocument).where(ServiceDocument.document_id == doc.id)
        )
        for sid in valid_ids:
            self.db.add(ServiceDocument(service_id=sid, document_id=doc.id))
        await self.db.flush()

    async def create_document(
        self,
        doc_data: Dict[str, Any],
        service_ids: Optional[List[str]] = None,
    ) -> DocumentItem:
        doc = DocumentItem(**doc_data)
        self.db.add(doc)
        await self.db.flush()
        await self.sync_service_links(doc, service_ids=service_ids, service_titles=doc.services)
        return await self.get_by_id(doc.id)  # type: ignore

    async def update_document(
        self,
        doc: DocumentItem,
        update_data: Dict[str, Any],
        service_ids: Optional[List[str]] = None,
    ) -> DocumentItem:
        for field, value in update_data.items():
            if value is not None and hasattr(doc, field):
                setattr(doc, field, value)
        await self.db.flush()
        if service_ids is not None or "services" in update_data:
            await self.sync_service_links(
                doc,
                service_ids=service_ids,
                service_titles=update_data.get("services", doc.services),
            )
        return await self.get_by_id(doc.id)  # type: ignore

    async def delete_document(self, doc: DocumentItem) -> bool:
        await self.db.delete(doc)
        await self.db.flush()
        return True

    async def count_documents(self) -> int:
        stmt = select(func.count(DocumentItem.id)).where(DocumentItem.is_active == True)
        result = await self.db.execute(stmt)
        return result.scalar() or 0
