from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.center_repository import CenterRepository
from app.repositories.chat_repository import ChatRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.service_repository import ServiceRepository
from app.repositories.user_repository import UserRepository
from app.schemas.admin import (
    AIProviderHealthItem,
    AIProvidersStatusResponse,
    AdminStats,
    AuditLogResponse,
    CategoryStat,
    CenterTypeStat,
    MonthlyQueryStat,
)
from app.services.ai_provider_manager import ai_provider_manager
from app.schemas.auth import UserResponse


class AdminService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.service_repo = ServiceRepository(db)
        self.doc_repo = DocumentRepository(db)
        self.center_repo = CenterRepository(db)
        self.chat_repo = ChatRepository(db)
        self.audit_repo = AuditRepository(db)

    async def get_dashboard_stats(self) -> AdminStats:
        user_count = await self.user_repo.count_users()
        service_count = await self.service_repo.count_services()
        doc_count = await self.doc_repo.count_documents()
        center_count = await self.center_repo.count_centers()
        query_count = await self.chat_repo.count_messages()

        services_by_cat = await self.service_repo.count_by_category()
        centers_by_tp = await self.center_repo.count_by_type()
        monthly_rows = await self.chat_repo.get_monthly_query_stats()

        resolved_total = sum(row["resolved"] for row in monthly_rows)
        resolution_rate = (
            round((resolved_total / query_count) * 100.0, 1) if query_count > 0 else 0.0
        )

        return AdminStats(
            total_users=user_count,
            total_services=service_count,
            total_documents=doc_count,
            total_centers=center_count,
            total_queries=query_count,
            resolution_rate=resolution_rate,
            queries_by_month=[MonthlyQueryStat(**row) for row in monthly_rows],
            services_by_category=[CategoryStat(**c) for c in services_by_cat],
            centers_by_type=[CenterTypeStat(**ct) for ct in centers_by_tp],
        )

    def get_ai_provider_status(self) -> AIProvidersStatusResponse:
        status_payload = ai_provider_manager.get_safe_status()
        return AIProvidersStatusResponse(
            primary_provider=status_payload["primary_provider"],
            fallback_chain=status_payload["fallback_chain"],
            configured_gemini_keys_count=status_payload.get("configured_gemini_keys_count", 0),
            max_gemini_slots=status_payload.get("max_gemini_slots", 10),
            timeout_seconds=status_payload["timeout_seconds"],
            connect_timeout_seconds=status_payload["connect_timeout_seconds"],
            total_deadline_seconds=status_payload["total_deadline_seconds"],
            cooldown_seconds=status_payload["cooldown_seconds"],
            providers=[AIProviderHealthItem(**item) for item in status_payload["providers"]],
        )

    async def get_audit_logs(
        self,
        limit: int = 50,
        skip: int = 0,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
    ) -> List[AuditLogResponse]:
        logs = await self.audit_repo.get_recent_logs(
            limit=limit, skip=skip, action=action, entity_type=entity_type
        )
        return [
            AuditLogResponse(
                id=log.id,
                admin_id=log.admin_id,
                admin_email=log.admin_email,
                action=log.action,
                entity_type=log.entity_type,
                entity_id=log.entity_id,
                details=log.details or {},
                ip_address=log.ip_address,
                created_at=log.created_at,
            )
            for log in logs
        ]

    async def list_users(
        self,
        query: Optional[str] = None,
        role: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[UserResponse]:
        users = await self.user_repo.list_users(query=query, role=role, skip=skip, limit=limit)
        results: List[UserResponse] = []
        for u in users:
            saved_ids = await self.user_repo.get_saved_service_ids(u.id)
            results.append(
                UserResponse(
                    id=u.id,
                    name=u.name,
                    email=u.email,
                    role=u.role,
                    auth_provider=u.auth_provider,
                    avatar_url=u.avatar_url,
                    phone=u.phone,
                    state=u.state,
                    is_active=u.is_active,
                    saved_service_ids=saved_ids,
                    last_login_at=u.last_login_at,
                    created_at=u.created_at,
                )
            )
        return results

    async def update_user_role(
        self,
        target_user_id: str,
        new_role: str,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> UserResponse:
        target = await self.user_repo.get_by_id(target_user_id)
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User '{target_user_id}' not found.",
            )

        if target.id == admin_user.id and new_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot revoke their own administrative role.",
            )

        if target.role == "admin" and new_role != "admin":
            active_admins = await self.user_repo.count_active_admins()
            if active_admins <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot demote the last active administrator.",
                )

        previous_role = target.role
        updated = await self.user_repo.update_user(target, {"role": new_role})
        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="UPDATE_ROLE",
            entity_type="USER",
            entity_id=target.id,
            details={"previous_role": previous_role, "new_role": new_role, "target_email": target.email},
            ip_address=ip_address,
        )
        await self.db.commit()

        saved_ids = await self.user_repo.get_saved_service_ids(updated.id)
        return UserResponse(
            id=updated.id,
            name=updated.name,
            email=updated.email,
            role=updated.role,
            auth_provider=updated.auth_provider,
            avatar_url=updated.avatar_url,
            phone=updated.phone,
            state=updated.state,
            is_active=updated.is_active,
            saved_service_ids=saved_ids,
            last_login_at=updated.last_login_at,
            created_at=updated.created_at,
        )

    async def update_user_status(
        self,
        target_user_id: str,
        is_active: bool,
        admin_user: User,
        ip_address: Optional[str] = None,
    ) -> UserResponse:
        target = await self.user_repo.get_by_id(target_user_id)
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User '{target_user_id}' not found.",
            )

        if target.id == admin_user.id and not is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot deactivate their own account.",
            )

        if target.role == "admin" and not is_active:
            active_admins = await self.user_repo.count_active_admins()
            if active_admins <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot deactivate the last active administrator.",
                )

        updated = await self.user_repo.update_user(target, {"is_active": is_active})
        if not is_active:
            await self.user_repo.revoke_all_user_refresh_tokens(target.id)

        await self.audit_repo.log_action(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action="UPDATE_STATUS",
            entity_type="USER",
            entity_id=target.id,
            details={"is_active": is_active, "target_email": target.email},
            ip_address=ip_address,
        )
        await self.db.commit()

        saved_ids = await self.user_repo.get_saved_service_ids(updated.id)
        return UserResponse(
            id=updated.id,
            name=updated.name,
            email=updated.email,
            role=updated.role,
            auth_provider=updated.auth_provider,
            avatar_url=updated.avatar_url,
            phone=updated.phone,
            state=updated.state,
            is_active=updated.is_active,
            saved_service_ids=saved_ids,
            last_login_at=updated.last_login_at,
            created_at=updated.created_at,
        )
