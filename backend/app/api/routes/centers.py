from typing import List, Optional
import httpx
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_admin_user, get_db
from app.models.user import User
from app.schemas.center import CenterCreate, CenterResponse, CenterUpdate
from app.services.center_service import CenterService

router = APIRouter(prefix="/centers", tags=["Service Centers"])


@router.get(
    "/detect-location",
    summary="Auto-detect citizen locality & coordinates via IP geolocation",
)
async def detect_location():
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(
                "https://ipapi.co/json/",
                headers={"User-Agent": "eGovCivic/1.0"}
            )
            if resp.status_code == 200:
                data = resp.json()
                city = data.get("city") or "Koothanallur"
                region = data.get("region") or "Tamil Nadu"
                lat = float(data.get("latitude") or 10.70)
                lng = float(data.get("longitude") or 79.5333)
                pincode = data.get("postal") or "614101"
                return {
                    "city": city,
                    "state": region,
                    "pincode": pincode,
                    "lat": lat,
                    "lng": lng,
                    "label": f"{city}, {region}",
                    "source": "ip"
                }
    except Exception:
        pass

    return {
        "city": "Koothanallur",
        "state": "Tamil Nadu",
        "pincode": "614101",
        "lat": 10.70,
        "lng": 79.5333,
        "label": "Koothanallur, Tamil Nadu",
        "source": "fallback"
    }



@router.get(
    "",
    response_model=List[CenterResponse],
    summary="List service centers with filtering, search, and optional geolocation distance sorting",
)
async def list_centers(
    type: Optional[str] = Query(None, description="Center type filter (csc, aadhaar, passport, eseva, taluk)"),
    city: Optional[str] = Query(None, description="City filter"),
    state: Optional[str] = Query(None, description="State filter"),
    q: Optional[str] = Query(None, description="Search term for name, address, or pincode"),
    latitude: Optional[float] = Query(None, description="Citizen current latitude for distance sorting"),
    longitude: Optional[float] = Query(None, description="Citizen current longitude for distance sorting"),
    active_only: bool = Query(True, description="Filter only active centers"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    return await service.get_centers(
        center_type=type,
        city=city,
        state=state,
        query=q,
        active_only=active_only,
        skip=skip,
        limit=limit,
        user_lat=latitude,
        user_lng=longitude,
    )


@router.get(
    "/nearby",
    response_model=List[CenterResponse],
    summary="Find nearby service centers within a radius (in kilometers) sorted by distance",
)
async def get_nearby_centers(
    latitude: float = Query(..., description="Latitude coordinate"),
    longitude: float = Query(..., description="Longitude coordinate"),
    radius: float = Query(25.0, ge=1.0, le=500.0, description="Search radius in kilometers"),
    type: Optional[str] = Query(None, description="Optional center type filter"),
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    return await service.get_nearby_centers(
        latitude=latitude,
        longitude=longitude,
        radius_km=radius,
        center_type=type,
    )


@router.get(
    "/{center_id}",
    response_model=CenterResponse,
    summary="Get single service center details",
)
async def get_center(
    center_id: str,
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    return await service.get_center_by_id(center_id)


@router.post(
    "",
    response_model=CenterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new service center (Admin only)",
)
async def create_center(
    data: CenterCreate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    ip = request.client.host if request.client else None
    return await service.create_center(data, admin_user, ip)


@router.put(
    "/{center_id}",
    response_model=CenterResponse,
    summary="Update an existing service center (Admin only)",
)
async def update_center(
    center_id: str,
    data: CenterUpdate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    ip = request.client.host if request.client else None
    return await service.update_center(center_id, data, admin_user, ip)


@router.delete(
    "/{center_id}",
    summary="Delete a service center (Admin only)",
)
async def delete_center(
    center_id: str,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    ip = request.client.host if request.client else None
    await service.delete_center(center_id, admin_user, ip)
    return {"status": "success", "message": f"Service center '{center_id}' successfully deleted."}
