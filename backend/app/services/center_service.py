import math
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.center import ServiceCenter
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.center_repository import CenterRepository
from app.schemas.center import CenterCreate, CenterResponse, CenterUpdate


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points in kilometers."""
    R = 6371.0  # Radius of Earth in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)


class CenterService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CenterRepository(db)
        self.audit_repo = AuditRepository(db)

    def _to_response(self, c: ServiceCenter, distance_km: Optional[float] = None) -> CenterResponse:
        return CenterResponse(
            id=c.id,
            name=c.name,
            type=c.type,
            address=c.address,
            city=c.city,
            state=c.state,
            pincode=c.pincode,
            lat=c.lat,
            lng=c.lng,
            phone=c.phone,
            email=c.email,
            opening_hours=c.opening_hours,
            working_days=c.working_days,
            services_offered=c.services_offered or [],
            is_active=c.is_active,
            distance_km=distance_km,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )

    async def get_centers(
        self,
        center_type: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        query: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100,
        user_lat: Optional[float] = None,
        user_lng: Optional[float] = None,
    ) -> List[CenterResponse]:
        centers = await self.repo.get_all(
            center_type=center_type,
            city=city,
            state=state,
            query=query,
            active_only=active_only,
            skip=skip,
            limit=limit,
        )

        responses = []
        for c in centers:
            dist = None
            if user_lat is not None and user_lng is not None:
                dist = calculate_haversine_distance(user_lat, user_lng, c.lat, c.lng)
            responses.append(self._to_response(c, distance_km=dist))

        if user_lat is not None and user_lng is not None:
            responses.sort(key=lambda x: x.distance_km if x.distance_km is not None else 99999)

        return responses

    async def get_nearby_centers(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 25.0,
        center_type: Optional[str] = None,
    ) -> List[CenterResponse]:
        all_centers = await self.repo.get_all(center_type=center_type, active_only=True, limit=500)
        nearby: List[CenterResponse] = []

        for c in all_centers:
            dist = calculate_haversine_distance(latitude, longitude, c.lat, c.lng)
            if dist <= radius_km:
                nearby.append(self._to_response(c, distance_km=dist))

        nearby.sort(key=lambda x: x.distance_km if x.distance_km is not None else 99999)
        return nearby

    async def get_center_by_id(self, center_id: str) -> CenterResponse:
        center = await self.repo.get_by_id(center_id)
        if not center:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service center with ID '{center_id}' not found.",
            )
        return self._to_response(center)

    async def create_center(
        self,
        data: CenterCreate,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> CenterResponse:
        center_id = data.id or f"cnt-{uuid.uuid4().hex[:8]}"
        existing = await self.repo.get_by_id(center_id)
        if existing:
            center_id = f"{center_id}-{uuid.uuid4().hex[:4]}"

        center_dict = data.model_dump(exclude={"id"})
        center_dict["id"] = center_id

        created = await self.repo.create_center(center_dict)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="CREATE",
            entity_type="CENTER",
            entity_id=center_id,
            details={"name": data.name, "type": data.type, "city": data.city},
            ip_address=ip_address,
        )

        return self._to_response(created)

    async def update_center(
        self,
        center_id: str,
        data: CenterUpdate,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> CenterResponse:
        center = await self.repo.get_by_id(center_id)
        if not center:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service center with ID '{center_id}' not found.",
            )

        update_dict = data.model_dump(exclude_unset=True)
        updated = await self.repo.update_center(center, update_dict)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="UPDATE",
            entity_type="CENTER",
            entity_id=center_id,
            details={"updated_fields": list(update_dict.keys())},
            ip_address=ip_address,
        )

        return self._to_response(updated)

    async def delete_center(
        self,
        center_id: str,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> bool:
        center = await self.repo.get_by_id(center_id)
        if not center:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service center with ID '{center_id}' not found.",
            )

        success = await self.repo.delete_center(center_id)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="DELETE",
            entity_type="CENTER",
            entity_id=center_id,
            details={"deleted_name": center.name},
            ip_address=ip_address,
        )

        return success
