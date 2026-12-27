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

        if query:
            q = f"%{query.lower().strip()}%"
            stmt = stmt.where(
                or_(
                    func.lower(ServiceCenter.name).like(q),
                    func.lower(ServiceCenter.address).like(q),
                    func.lower(ServiceCenter.city).like(q),
                    func.lower(ServiceCenter.pincode).like(q),
                )
            )

        stmt = stmt.order_by(ServiceCenter.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_center(self, center_data: Dict[str, Any]) -> ServiceCenter:
        center = ServiceCenter(**center_data)
        self.db.add(center)
        await self.db.commit()
        await self.db.refresh(center)
        return center

    async def update_center(self, center: ServiceCenter, update_data: Dict[str, Any]) -> ServiceCenter:
        for field, value in update_data.items():
            if value is not None and hasattr(center, field):
                setattr(center, field, value)
        await self.db.commit()
        await self.db.refresh(center)
        return center

    async def delete_center(self, center_id: str) -> bool:
        center = await self.get_by_id(center_id)
        if not center:
            return False
        await self.db.delete(center)
        await self.db.commit()
        return True

    async def count_centers(self) -> int:
        stmt = select(func.count(ServiceCenter.id))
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
