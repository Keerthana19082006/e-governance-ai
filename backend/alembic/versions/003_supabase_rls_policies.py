"""Enable Supabase PostgreSQL Row Level Security (RLS) policies and privilege guards

Revision ID: 003_supabase_rls_policies
Revises: 002_supabase_auth_integrity
Create Date: 2026-12-27 16:00:00.000000

"""
from pathlib import Path
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "003_supabase_rls_policies"
down_revision: Union[str, None] = "002_supabase_auth_integrity"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RLS_SQL_PATH = Path(__file__).resolve().parents[2] / "supabase" / "rls_policies.sql"


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    sql_script = RLS_SQL_PATH.read_text(encoding="utf-8")
    bind.execute(sa.text(sql_script))


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    tables = [
        "users",
        "user_saved_services",
        "refresh_tokens",
        "revoked_access_tokens",
        "government_services",
        "application_steps",
        "service_faqs",
        "documents",
        "service_documents",
        "service_centers",
        "chat_conversations",
        "chat_messages",
        "admin_audit_logs",
    ]
    for tbl in tables:
        bind.execute(sa.text(f"ALTER TABLE public.{tbl} DISABLE ROW LEVEL SECURITY;"))
    bind.execute(sa.text("DROP TRIGGER IF EXISTS trg_prevent_user_privilege_escalation ON public.users;"))
    bind.execute(sa.text("DROP FUNCTION IF EXISTS public.prevent_user_privilege_escalation();"))
    bind.execute(sa.text("DROP FUNCTION IF EXISTS public.is_admin_user();"))

