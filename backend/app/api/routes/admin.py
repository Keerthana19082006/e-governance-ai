from typing import List
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_admin_user, get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.admin import AdminStats, AuditLogResponse
from app.schemas.auth import UserResponse
from app.schemas.center import CenterCreate, CenterResponse
from app.schemas.service import ServiceCreate, ServiceResponse
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.center_service import CenterService
from app.services.gov_service import GovService

router = APIRouter(prefix="/admin", tags=["Admin Management"])


@router.get(
    "/stats",
    response_model=AdminStats,
    summary="Get aggregated portal analytics, query resolution, and distribution metrics",
)
async def get_admin_stats(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
):
    admin_service = AdminService(db)
    return await admin_service.get_dashboard_stats()


@router.get(
    "/logs",
    response_model=List[AuditLogResponse],
    summary="Get recent administrative audit logs",
)
async def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
):
    admin_service = AdminService(db)
    return await admin_service.get_audit_logs(limit)


@router.post(
    "/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new government service (Admin route)",
)
async def admin_create_service(
    data: ServiceCreate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    ip = request.client.host if request.client else None
    return await service.create_service(data, admin_user, ip)


@router.delete(
    "/services/{service_id}",
    summary="Delete a government service (Admin route)",
)
async def admin_delete_service(
    service_id: str,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = GovService(db)
    ip = request.client.host if request.client else None
    await service.delete_service(service_id, admin_user, ip)
    return {"status": "success", "message": f"Service '{service_id}' successfully deleted."}


@router.post(
    "/centers",
    response_model=CenterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new service center (Admin route)",
)
async def admin_create_center(
    data: CenterCreate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    service = CenterService(db)
    ip = request.client.host if request.client else None
    return await service.create_center(data, admin_user, ip)


@router.get(
    "/users",
    response_model=List[UserResponse],
    summary="List registered users (Admin only)",
)
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    user_repo = UserRepository(db)
    auth_service = AuthService(db)
    users = await user_repo.get_multi(skip=skip, limit=limit)
    return [await auth_service.get_user_profile(u) for u in users]
