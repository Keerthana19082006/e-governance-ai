from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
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


class AdminUserRoleUpdate(CamelModel):
    role: Literal["citizen", "admin"]


class AdminUserStatusUpdate(CamelModel):
    is_active: bool


class AIProviderHealthItem(CamelModel):
    key_slot: str
    provider: str
    key_env_var: str
    priority: int
    model: str
    configured: bool
    status: str
    success_count: int
    failure_count: int
    last_latency_ms: Optional[float] = None
    last_error_type: Optional[str] = None
    last_error_message: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    cooldown_remaining_seconds: float = 0.0


class AIProvidersStatusResponse(CamelModel):
    primary_provider: str
    fallback_chain: List[str]
    configured_gemini_keys_count: int = 0
    max_gemini_slots: int = 10
    timeout_seconds: float
    connect_timeout_seconds: float = 3.0
    total_deadline_seconds: float = 20.0
    cooldown_seconds: float = 30.0
    providers: List[AIProviderHealthItem]
