from typing import Any, Dict, List, Optional
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.center import ServiceCenter
from app.repositories.base import BaseRepository


class CenterRepository(BaseRepository[ServiceCenter]):
    def __init__(self, db: AsyncSession):
        super().__init__(ServiceCenter, db)

    async def get_by_id(self, center_id: str) -> Optional[ServiceCenter]:
        stmt = select(ServiceCenter).where(ServiceCenter.id == center_id)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_all(
        self,
        center_type: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        query: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100,
        queries: Optional[List[str]] = None,
    ) -> List[ServiceCenter]:
        stmt = select(ServiceCenter)

        if active_only:
            stmt = stmt.where(ServiceCenter.is_active == True)

        if center_type and center_type.lower() != "all":
            stmt = stmt.where(ServiceCenter.type == center_type.lower().strip())

        if city:
            stmt = stmt.where(func.lower(ServiceCenter.city) == city.lower().strip())

        if state:
            stmt = stmt.where(func.lower(ServiceCenter.state) == state.lower().strip())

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
                        func.lower(ServiceCenter.name).like(q),
                        func.lower(ServiceCenter.address).like(q),
                        func.lower(ServiceCenter.city).like(q),
                        func.lower(ServiceCenter.pincode).like(q),
                    ]
                )
            stmt = stmt.where(or_(*clauses))

        stmt = stmt.order_by(ServiceCenter.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_in_bounding_box(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
        center_type: Optional[str] = None,
        active_only: bool = True,
    ) -> List[ServiceCenter]:
        stmt = select(ServiceCenter).where(
            ServiceCenter.lat >= min_lat,
            ServiceCenter.lat <= max_lat,
            ServiceCenter.lng >= min_lng,
            ServiceCenter.lng <= max_lng,
        )
        if active_only:
            stmt = stmt.where(ServiceCenter.is_active == True)
        if center_type and center_type.lower() != "all":
            stmt = stmt.where(ServiceCenter.type == center_type.lower().strip())

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_center(self, center_data: Dict[str, Any]) -> ServiceCenter:
        center = ServiceCenter(**center_data)
        self.db.add(center)
        await self.db.flush()
        await self.db.refresh(center)
        return center

    async def update_center(self, center: ServiceCenter, update_data: Dict[str, Any]) -> ServiceCenter:
        for field, value in update_data.items():
            if value is not None and hasattr(center, field):
                setattr(center, field, value)
        await self.db.flush()
        await self.db.refresh(center)
        return center

    async def delete_center(self, center: ServiceCenter) -> bool:
        await self.db.delete(center)
        await self.db.flush()
        return True

    async def count_centers(self) -> int:
        stmt = select(func.count(ServiceCenter.id)).where(ServiceCenter.is_active == True)
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def count_by_type(self) -> List[Dict[str, Any]]:
        stmt = (
            select(ServiceCenter.type, func.count(ServiceCenter.id))
            .where(ServiceCenter.is_active == True)
            .group_by(ServiceCenter.type)
        )
        result = await self.db.execute(stmt)
        type_labels = {
            "csc": "Common Service Centers (CSC)",
            "aadhaar": "Aadhaar Seva Kendras (ASK)",
            "passport": "Passport Seva Kendras (PSK)",
            "eseva": "e-Sevai / Meeseva Centers",
            "taluk": "Taluk / Tehsildar Offices",
        }
        return [
            {"name": type_labels.get(row[0], row[0].upper()), "count": row[1]}
            for row in result.all()
        ]
