from typing import Any, Dict, List, Optional
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.service import ApplicationStep, GovernmentService, ServiceFAQ
from app.repositories.base import BaseRepository


class ServiceRepository(BaseRepository[GovernmentService]):
    def __init__(self, db: AsyncSession):
        super().__init__(GovernmentService, db)

    async def get_by_id(self, service_id: str) -> Optional[GovernmentService]:
        stmt = (
            select(GovernmentService)
            .where(GovernmentService.id == service_id)
            .options(
                selectinload(GovernmentService.steps),
                selectinload(GovernmentService.faqs),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_by_code(self, code: str) -> Optional[GovernmentService]:
        stmt = (
            select(GovernmentService)
            .where(GovernmentService.code == code)
            .options(
                selectinload(GovernmentService.steps),
                selectinload(GovernmentService.faqs),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def search(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 50,
        sort_by: str = "popular",
    ) -> List[GovernmentService]:
        stmt = (
            select(GovernmentService)
            .options(
                selectinload(GovernmentService.steps),
                selectinload(GovernmentService.faqs),
            )
        )

        if active_only:
            stmt = stmt.where(GovernmentService.is_active == True)

        if category and category.lower() != "all":
            stmt = stmt.where(GovernmentService.category == category.lower().strip())

        if query:
            q = f"%{query.lower().strip()}%"
            stmt = stmt.where(
                or_(
                    func.lower(GovernmentService.title).like(q),
                    func.lower(GovernmentService.code).like(q),
                    func.lower(GovernmentService.short_description).like(q),
                    func.lower(GovernmentService.full_description).like(q),
                )
            )

        if sort_by == "popular":
            stmt = stmt.order_by(GovernmentService.is_popular.desc(), GovernmentService.title.asc())
        elif sort_by == "title":
            stmt = stmt.order_by(GovernmentService.title.asc())
        elif sort_by == "recent":
            stmt = stmt.order_by(GovernmentService.created_at.desc())
        else:
            stmt = stmt.order_by(GovernmentService.title.asc())

        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_categories(self) -> List[str]:
        stmt = (
            select(GovernmentService.category)
            .where(GovernmentService.is_active == True)
            .distinct()
            .order_by(GovernmentService.category.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_service(
        self,
        service_data: Dict[str, Any],
        steps_data: Optional[List[Dict[str, Any]]] = None,
        faqs_data: Optional[List[Dict[str, Any]]] = None,
    ) -> GovernmentService:
        service = GovernmentService(**service_data)
        if steps_data:
            service.steps = [ApplicationStep(**step) for step in steps_data]
        if faqs_data:
            service.faqs = [ServiceFAQ(**faq) for faq in faqs_data]

        self.db.add(service)
        await self.db.commit()
        await self.db.refresh(service)
        return await self.get_by_id(service.id)  # type: ignore

    async def update_service(
        self,
        service: GovernmentService,
        update_data: Dict[str, Any],
        steps_data: Optional[List[Dict[str, Any]]] = None,
        faqs_data: Optional[List[Dict[str, Any]]] = None,
    ) -> GovernmentService:
        for field, value in update_data.items():
            if value is not None and hasattr(service, field):
                setattr(service, field, value)

        if steps_data is not None:
            service.steps.clear()
            for step in steps_data:
                service.steps.append(ApplicationStep(**step))

        if faqs_data is not None:
            service.faqs.clear()
            for faq in faqs_data:
                service.faqs.append(ServiceFAQ(**faq))

        await self.db.commit()
        await self.db.refresh(service)
        return await self.get_by_id(service.id)  # type: ignore

    async def delete_service(self, service_id: str) -> bool:
        service = await self.get_by_id(service_id)
        if not service:
            return False
        await self.db.delete(service)
        await self.db.commit()
        return True

    async def count_services(self) -> int:
        stmt = select(func.count(GovernmentService.id))
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def count_by_category(self) -> List[Dict[str, Any]]:
        stmt = (
            select(GovernmentService.category, func.count(GovernmentService.id))
            .where(GovernmentService.is_active == True)
            .group_by(GovernmentService.category)
        )
        result = await self.db.execute(stmt)
        return [{"name": row[0], "value": row[1]} for row in result.all()]
