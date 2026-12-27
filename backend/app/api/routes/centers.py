import ipaddress
from typing import List, Optional
import httpx
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_admin_user, get_db
from app.core.rate_limit import get_client_ip
from app.models.user import User
from app.schemas.center import CenterCreate, CenterResponse, CenterUpdate
from app.services.center_service import CenterService

router = APIRouter(prefix="/centers", tags=["Service Centers"])


def _is_public_ip(raw_ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(raw_ip)
        return not (addr.is_private or addr.is_loopback or addr.is_reserved or addr.is_link_local)
    except ValueError:
        return False


@router.get(
    "/detect-location",
    summary="Detect citizen locality from client IP when publicly routable",
)
async def detect_location(request: Request):
    client_ip = get_client_ip(request)
    if not _is_public_ip(client_ip):
        return {
            "detected": False,
            "source": "local_network",
            "city": None,
            "state": None,
            "pincode": None,
            "lat": None,
            "lng": None,
            "label": None,
        }

    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(
                f"https://ipapi.co/{client_ip}/json/",
                headers={"User-Agent": "eGovCivic/2.0"},
            )
            if resp.status_code == 200:
                data = resp.json()
                lat = data.get("latitude")
                lng = data.get("longitude")
                city = data.get("city")
                region = data.get("region")
                if lat is not None and lng is not None and city:
                    return {
                        "detected": True,
                        "city": city,
                        "state": region or "",
                        "pincode": data.get("postal") or "",
                        "lat": float(lat),
                        "lng": float(lng),
                        "label": f"{city}, {region}" if region else city,
                        "source": "ip",
                    }
    except Exception:
        pass

    return {
        "detected": False,
        "source": "unavailable",
        "city": None,
        "state": None,
        "pincode": None,
        "lat": None,
        "lng": None,
        "label": None,
    }


@router.get(
    "",
    response_model=List[CenterResponse],
    summary="List service centers with filtering, search, and optional distance sorting",
)
async def list_centers(
    type: Optional[str] = Query(None, description="Center type filter (csc, aadhaar, passport, eseva, taluk)"),
    city: Optional[str] = Query(None, description="City filter"),
    state: Optional[str] = Query(None, description="State filter"),
    q: Optional[str] = Query(None, description="Search term for name, address, or pincode"),
    latitude: Optional[float] = Query(None, ge=-90.0, le=90.0),
    longitude: Optional[float] = Query(None, ge=-180.0, le=180.0),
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
    summary="Find nearby service centers within a radius (km) sorted by distance",
)
async def get_nearby_centers(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    radius: float = Query(25.0, ge=1.0, le=500.0),
    type: Optional[str] = Query(None),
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
    return await service.create_center(data, admin_user, get_client_ip(request))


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
    return await service.update_center(center_id, data, admin_user, get_client_ip(request))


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
    await service.delete_center(center_id, admin_user, get_client_ip(request))
    return {"status": "success", "message": f"Service center '{center_id}' successfully deleted."}
