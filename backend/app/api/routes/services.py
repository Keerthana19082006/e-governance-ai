from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_admin_user, get_db
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.schemas.service import (
    ServiceCreate,
    ServiceGuidanceResponse,
    ServiceResponse,
    ServiceUpdate,
)
from app.services.document_service import DocumentService
from app.services.gov_service import GovService

router = APIRouter(prefix="/services", tags=["Government Services"])


@router.get(
    "",
    response_model=List[ServiceResponse],
    summary="List government services with filtering, search, and pagination",
)
async def list_services(
    q: Optional[str] = Query(None, description="Search term for title, description, or code"),
    category: Optional[str] = Query(None, description="Category filter (e.g. identity, transport, welfare)"),
    active_only: bool = Query(True, description="Filter only active services"),
    skip: int = Query(0, ge=0, description="Pagination skip offset"),
    limit: int = Query(50, ge=1, le=100, description="Pagination limit"),
    sort_by: str = Query("popular", description="Sort by 'popular', 'title', or 'recent'"),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    return await service.get_services(
        query=q,
        category=category,
        active_only=active_only,
        skip=skip,
        limit=limit,
        sort_by=sort_by,
    )


@router.get(
    "/search",
    response_model=List[ServiceResponse],
    summary="Search government services by query keyword",
)
async def search_services(
    q: str = Query(..., min_length=1, description="Search term"),
    category: Optional[str] = Query(None, description="Optional category filter"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    return await service.get_services(
        query=q,
        category=category,
        active_only=True,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/categories",
    response_model=List[str],
    summary="List all distinct government service categories",
)
async def list_categories(
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    return await service.get_categories()


@router.get(
    "/{service_id}",
    response_model=ServiceResponse,
    summary="Get single government service details by ID",
)
async def get_service(
    service_id: str,
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    return await service.get_service_by_id(service_id)


@router.get(
    "/{service_id}/documents",
    response_model=List[DocumentResponse],
    summary="Get required documents for a specific service",
)
async def get_service_documents(
    service_id: str,
    db: AsyncSession = Depends(get_db),
):
    doc_service = DocumentService(db)
    return await doc_service.get_documents_for_service(service_id)


@router.get(
    "/{service_id}/guidance",
    response_model=ServiceGuidanceResponse,
    summary="Get application guidance, eligibility, steps, fee, and official portal",
)
async def get_service_guidance(
    service_id: str,
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    return await service.get_guidance(service_id)


@router.post(
    "",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new government service (Admin only)",
)
async def create_service(
    data: ServiceCreate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    ip = request.client.host if request.client else None
    return await service.create_service(data, admin_user, ip)


@router.put(
    "/{service_id}",
    response_model=ServiceResponse,
    summary="Update an existing government service (Admin only)",
)
async def update_service(
    service_id: str,
    data: ServiceUpdate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    ip = request.client.host if request.client else None
    return await service.update_service(service_id, data, admin_user, ip)


@router.delete(
    "/{service_id}",
    summary="Delete a government service (Admin only)",
)
async def delete_service(
    service_id: str,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    ip = request.client.host if request.client else None
    await service.delete_service(service_id, admin_user, ip)
    return {"status": "success", "message": f"Service '{service_id}' successfully deleted."}
