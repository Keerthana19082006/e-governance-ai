from pathlib import Path
from alembic import command
from alembic.config import Config
import sqlalchemy as sa


def test_alembic_upgrade_and_downgrade_non_destructive(tmp_path, monkeypatch):
    db_path = tmp_path / "migration_test.db"
    sync_url = f"sqlite:///{db_path.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    alembic_ini = backend_dir / "alembic.ini"

    from app.core.config import settings
    monkeypatch.setattr(settings, "DATABASE_URL", f"sqlite+aiosqlite:///{db_path.as_posix()}")
    monkeypatch.setattr(settings, "SYNC_DATABASE_URL", sync_url)

    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", sync_url)

    # 1. Upgrade to initial schema 001
    command.upgrade(cfg, "001_initial_schema")

    # 2. Seed v1 rows (including an orphaned bookmark to test safe cleanup)
    engine = sa.create_engine(sync_url)
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO users (id, name, email, hashed_password, role, is_active, created_at, updated_at) "
                "VALUES ('u1', 'Existing User', 'existing@gov.in', 'hash', 'citizen', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO government_services (id, title, code, category, short_description, full_description, "
                "eligibility, required_documents, required_documents_count, processing_time, fee, "
                "official_portal_url, official_portal_name, icon_name, is_popular, is_active, created_at, updated_at) "
                "VALUES ('pan-card', 'PAN Card', 'ITD-1', 'identity', 's', 'f', '[]', '[]', 0, '7d', 'Free', "
                "'https://nsdl.com', 'NSDL', 'CreditCard', 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO documents (id, name, category, description, acceptable_proofs, instructions, services, is_active, created_at, updated_at) "
                "VALUES ('doc-1', 'Aadhaar', 'identity', 'ID', '[]', 'Inst', '[\"PAN Card\"]', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO user_saved_services (id, user_id, service_id, created_at) "
                "VALUES ('s1', 'u1', 'pan-card', CURRENT_TIMESTAMP), ('s2', 'u1', 'ghost-service', CURRENT_TIMESTAMP)"
            )
        )

    # 3. Upgrade 001 -> head (002 + 003) and verify existing data survived + normalized links backfilled
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        user_row = conn.execute(
            sa.text("SELECT email, auth_provider FROM users WHERE id = 'u1'")
        ).fetchone()
        assert user_row == ("existing@gov.in", "email")

        links = conn.execute(
            sa.text("SELECT service_id, document_id FROM service_documents")
        ).fetchall()
        assert ("pan-card", "doc-1") in links

        saved = conn.execute(
            sa.text("SELECT service_id FROM user_saved_services WHERE user_id = 'u1'")
        ).fetchall()
        assert saved == [("pan-card",)]

    # 4. Verify downgrade back to 001 and re-upgrade to head succeeds
    command.downgrade(cfg, "001_initial_schema")
    command.upgrade(cfg, "head")
    engine.dispose()


def test_supabase_rls_sql_covers_all_tables():
    backend_dir = Path(__file__).resolve().parents[2]
    rls_sql = (backend_dir / "supabase" / "rls_policies.sql").read_text(encoding="utf-8")
    expected_tables = [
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
    for tbl in expected_tables:
        assert f"ALTER TABLE public.{tbl} ENABLE ROW LEVEL SECURITY;" in rls_sql
    assert "CREATE OR REPLACE FUNCTION public.is_admin_user()" in rls_sql
    assert "prevent_user_privilege_escalation" in rls_sql

