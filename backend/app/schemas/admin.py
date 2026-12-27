from datetime import datetime
from typing import Any, Dict, List, Optional
from app.schemas.common import CamelModel


class MonthlyQueryStat(CamelModel):
    month: str
    queries: int
    resolved: int


class CategoryStat(CamelModel):
    name: str
    value: int


class CenterTypeStat(CamelModel):
    name: str
    count: int


class AdminStats(CamelModel):
    total_users: int
    total_services: int
    total_documents: int
    total_centers: int
    total_queries: int
    resolution_rate: float
    queries_by_month: List[MonthlyQueryStat]
    services_by_category: List[CategoryStat]
    centers_by_type: List[CenterTypeStat]


class AuditLogResponse(CamelModel):
    id: str
    admin_id: Optional[str] = None
    admin_email: str
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Dict[str, Any] = {}
    ip_address: Optional[str] = None
    created_at: datetime
