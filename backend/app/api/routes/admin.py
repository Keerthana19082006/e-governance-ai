from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_admin_user, get_db
from app.core.rate_limit import get_client_ip
from app.models.user import User
from app.schemas.admin import (
    AIProvidersStatusResponse,
    AdminStats,
    AdminUserRoleUpdate,
    AdminUserStatusUpdate,
    AuditLogResponse,
)
from app.schemas.auth import UserResponse
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Admin Management"])


@router.get(
    "/stats",
    response_model=AdminStats,
    summary="Get real aggregated portal analytics from PostgreSQL",
)
async def get_admin_stats(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
):
    admin_service = AdminService(db)
    return await admin_service.get_dashboard_stats()


@router.get(
    "/ai-status",
    response_model=AIProvidersStatusResponse,
    summary="Get sanitized AI provider failover status and telemetry (Admin only)",
)
async def get_ai_provider_status(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
):
    admin_service = AdminService(db)
    return admin_service.get_ai_provider_status()


@router.get(
    "/logs",
    response_model=List[AuditLogResponse],
    summary="Get recent administrative audit logs with pagination and filtering",
)
async def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0),
    action: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
):
    admin_service = AdminService(db)
    return await admin_service.get_audit_logs(
        limit=limit, skip=skip, action=action, entity_type=entity_type
    )


@router.get(
    "/users",
    response_model=List[UserResponse],
    summary="List registered users with search, role filtering, and pagination (Admin only)",
)
async def list_users(
    q: Optional[str] = Query(None, description="Filter by name, email, or state"),
    role: Optional[str] = Query(None, pattern="^(all|citizen|admin)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    admin_service = AdminService(db)
    return await admin_service.list_users(query=q, role=role, skip=skip, limit=limit)


@router.patch(
    "/users/{user_id}/role",
    response_model=UserResponse,
    summary="Assign citizen or admin role (Server-verified Admin only)",
)
async def update_user_role(
    user_id: str,
    data: AdminUserRoleUpdate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    admin_service = AdminService(db)
    return await admin_service.update_user_role(
        target_user_id=user_id,
        new_role=data.role,
        admin_user=admin_user,
        ip_address=get_client_ip(request),
    )


@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse,
    summary="Activate or deactivate a user account (Admin only)",
)
async def update_user_status(
    user_id: str,
    data: AdminUserStatusUpdate,
    request: Request,
    admin_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    admin_service = AdminService(db)
    return await admin_service.update_user_status(
        target_user_id=user_id,
        is_active=data.is_active,
        admin_user=admin_user,
        ip_address=get_client_ip(request),
    )
