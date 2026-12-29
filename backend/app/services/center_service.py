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


def _clean_optional_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


def _validate_coordinates(latitude: float, longitude: float) -> None:
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or latitude < -90.0
        or latitude > 90.0
        or longitude < -180.0
        or longitude > 180.0
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid geographical coordinates supplied.",
        )


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two coordinates in kilometers."""
    earth_radius_km = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(earth_radius_km * c, 2)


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
            district=None,
            state=c.state,
            pincode=c.pincode,
            lat=c.lat,
            lng=c.lng,
            phone=_clean_optional_text(c.phone),
            email=_clean_optional_text(c.email),
            opening_hours=_clean_optional_text(c.opening_hours),
            working_days=_clean_optional_text(c.working_days),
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
        if (user_lat is None) != (user_lng is None):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Both latitude and longitude must be provided together.",
            )
        if user_lat is not None and user_lng is not None:
            _validate_coordinates(user_lat, user_lng)

        centers = await self.repo.get_all(
            center_type=center_type,
            city=city,
            state=state,
            query=query,
            active_only=active_only,
            skip=skip,
            limit=limit,
        )

        responses: List[CenterResponse] = []
        for c in centers:
            dist = None
            if user_lat is not None and user_lng is not None:
                dist = calculate_haversine_distance(user_lat, user_lng, c.lat, c.lng)
            responses.append(self._to_response(c, distance_km=dist))

        if user_lat is not None and user_lng is not None:
            responses.sort(key=lambda x: x.distance_km if x.distance_km is not None else 99999.0)

        return responses

    async def get_nearby_centers(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 25.0,
        center_type: Optional[str] = None,
    ) -> List[CenterResponse]:
        _validate_coordinates(latitude, longitude)
        # SQL bounding-box pre-filter eliminates arbitrary row caps while scaling cleanly
        lat_delta = radius_km / 111.0
        cos_lat = max(abs(math.cos(math.radians(latitude))), 0.1)
        lng_delta = radius_km / (111.0 * cos_lat)

        candidates = await self.repo.get_in_bounding_box(
            min_lat=max(-90.0, latitude - lat_delta),
            max_lat=min(90.0, latitude + lat_delta),
            min_lng=max(-180.0, longitude - lng_delta),
            max_lng=min(180.0, longitude + lng_delta),
            center_type=center_type,
            active_only=True,
        )

        nearby: List[CenterResponse] = []
        for c in candidates:
            dist = calculate_haversine_distance(latitude, longitude, c.lat, c.lng)
            if dist <= radius_km:
                nearby.append(self._to_response(c, distance_km=dist))

        nearby.sort(key=lambda x: x.distance_km if x.distance_km is not None else 99999.0)
        return nearby

    async def search_by_location_text(
        self,
        location_query: str,
        center_type: Optional[str] = None,
        limit: int = 10,
    ) -> List[CenterResponse]:
        cleaned = (location_query or "").strip()
        if not cleaned:
            return []
        terms = [t.strip() for t in cleaned.replace(",", " ").split() if len(t.strip()) >= 2]
        if not terms:
            terms = [cleaned]
        matches = await self.repo.get_all(
            center_type=center_type,
            queries=terms,
            active_only=True,
            limit=max(limit * 3, 25),
        )
        lowered_terms = [t.lower() for t in terms]
        filtered: List[ServiceCenter] = []
        for c in matches:
            geo_fields = f"{c.city} {c.state} {c.address} {c.pincode}".lower()
            if any(term in geo_fields for term in lowered_terms):
                filtered.append(c)

        filtered.sort(
            key=lambda c: sum(
                (3 if term in c.city.lower() or term == c.pincode.lower() else 1)
                for term in lowered_terms
                if term in f"{c.city} {c.state} {c.address} {c.pincode}".lower()
            ),
            reverse=True,
        )
        return [self._to_response(c, distance_km=None) for c in filtered[:limit]]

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
        center_dict["type"] = center_dict["type"].lower().strip()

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
        await self.db.commit()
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
        if "type" in update_dict and update_dict["type"]:
            update_dict["type"] = update_dict["type"].lower().strip()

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
        await self.db.commit()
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

        deleted_name = center.name
        success = await self.repo.delete_center(center)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="DELETE",
            entity_type="CENTER",
            entity_id=center_id,
            details={"deleted_name": deleted_name},
            ip_address=ip_address,
        )
        await self.db.commit()
        return success
