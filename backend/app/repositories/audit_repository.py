from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit import AdminAuditLog
from app.repositories.base import BaseRepository


class AuditRepository(BaseRepository[AdminAuditLog]):
    def __init__(self, db: AsyncSession):
        super().__init__(AdminAuditLog, db)

    async def log_action(
        self,
        admin_email: str,
        action: str,
        entity_type: str,
        admin_id: Optional[str] = None,
        entity_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> AdminAuditLog:
        log_entry = AdminAuditLog(
            admin_id=admin_id,
            admin_email=admin_email,
            action=action.upper(),
            entity_type=entity_type.upper(),
            entity_id=entity_id,
            details=details or {},
            ip_address=ip_address,
        )
        self.db.add(log_entry)
        await self.db.flush()
        return log_entry

    async def get_recent_logs(
        self,
        limit: int = 50,
        skip: int = 0,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
    ) -> List[AdminAuditLog]:
        stmt = select(AdminAuditLog)
        if action:
            stmt = stmt.where(AdminAuditLog.action == action.upper().strip())
        if entity_type:
            stmt = stmt.where(AdminAuditLog.entity_type == entity_type.upper().strip())
        stmt = stmt.order_by(AdminAuditLog.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
