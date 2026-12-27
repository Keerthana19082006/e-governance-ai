"""Add Supabase auth columns, token revocation tables, relational constraints, and indexes

Revision ID: 002_supabase_auth_integrity
Revises: 001_initial_schema
Create Date: 2026-12-27 15:50:00.000000

"""
import json
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "002_supabase_auth_integrity"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    # 1. Extend users table safely for Supabase Auth & Google OAuth
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=True,
        )
        batch_op.add_column(sa.Column("supabase_uid", sa.String(length=64), nullable=True))
        batch_op.add_column(
            sa.Column("auth_provider", sa.String(length=32), nullable=False, server_default="email")
        )
        batch_op.add_column(sa.Column("avatar_url", sa.String(length=512), nullable=True))
        batch_op.add_column(sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_check_constraint("ck_users_role_valid", "role IN ('citizen', 'admin')")
        batch_op.create_index("ix_users_supabase_uid", ["supabase_uid"], unique=True)

    # 2. Refresh token rotation & access token revocation tables
    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("token_family", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)
    op.create_index("ix_refresh_tokens_jti", "refresh_tokens", ["jti"], unique=True)
    op.create_index("ix_refresh_tokens_token_family", "refresh_tokens", ["token_family"], unique=False)

    op.create_table(
        "revoked_access_tokens",
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("jti"),
    )
    op.create_index("ix_revoked_access_tokens_user_id", "revoked_access_tokens", ["user_id"], unique=False)
    op.create_index("ix_revoked_access_tokens_expires_at", "revoked_access_tokens", ["expires_at"], unique=False)

    # 3. Normalized service_documents join table
    op.create_table(
        "service_documents",
        sa.Column("service_id", sa.String(length=128), nullable=False),
        sa.Column("document_id", sa.String(length=128), nullable=False),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["service_id"], ["government_services.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("service_id", "document_id"),
    )
    op.create_index("ix_service_documents_document_id", "service_documents", ["document_id"], unique=False)

    # Backfill service_documents from existing documents.services JSON labels without data loss
    services_rows = bind.execute(sa.text("SELECT id, title FROM government_services")).fetchall()
    docs_rows = bind.execute(sa.text("SELECT id, services FROM documents")).fetchall()
    inserted_pairs = set()
    for svc_id, svc_title in services_rows:
        svc_title_lower = (svc_title or "").lower()
        for doc_id, raw_services in docs_rows:
            if isinstance(raw_services, str):
                try:
                    doc_services = json.loads(raw_services)
                except Exception:
                    doc_services = []
            elif isinstance(raw_services, list):
                doc_services = raw_services
            else:
                doc_services = []
            if any(
                str(label).lower() in svc_title_lower or svc_title_lower in str(label).lower()
                for label in doc_services
            ):
                pair = (svc_id, doc_id)
                if pair not in inserted_pairs:
                    inserted_pairs.add(pair)
                    bind.execute(
                        sa.text(
                            "INSERT INTO service_documents (service_id, document_id, is_mandatory) "
                            "VALUES (:service_id, :document_id, :is_mandatory)"
                        ),
                        {"service_id": svc_id, "document_id": doc_id, "is_mandatory": True},
                    )

    # 4. Enforce FK & uniqueness on user_saved_services safely
    bind.execute(
        sa.text(
            "DELETE FROM user_saved_services WHERE service_id NOT IN (SELECT id FROM government_services)"
        )
    )
    bind.execute(
        sa.text(
            "DELETE FROM user_saved_services WHERE id NOT IN ("
            "SELECT MIN(id) FROM user_saved_services GROUP BY user_id, service_id"
            ")"
        )
    )
    with op.batch_alter_table("user_saved_services") as batch_op:
        batch_op.create_foreign_key(
            "fk_user_saved_services_service_id",
            "government_services",
            ["service_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_unique_constraint("uq_user_saved_service", ["user_id", "service_id"])

    # 5. Chat session ownership & indexing
    with op.batch_alter_table("chat_conversations") as batch_op:
        batch_op.add_column(sa.Column("guest_session_hash", sa.String(length=128), nullable=True))
        batch_op.create_index("ix_chat_conversations_guest_session_hash", ["guest_session_hash"], unique=False)
        batch_op.create_index("ix_chat_conversations_user_updated", ["user_id", "updated_at"], unique=False)

    with op.batch_alter_table("chat_messages") as batch_op:
        batch_op.create_index("ix_chat_messages_conv_created", ["conversation_id", "created_at"], unique=False)

    # 6. Geospatial & audit indexes + coordinate constraints
    with op.batch_alter_table("service_centers") as batch_op:
        batch_op.create_index("ix_service_centers_lat_lng", ["lat", "lng"], unique=False)
        batch_op.create_index("ix_service_centers_city_state_type", ["city", "state", "type"], unique=False)
        batch_op.create_check_constraint("ck_service_centers_lat", "lat >= -90 AND lat <= 90")
        batch_op.create_check_constraint("ck_service_centers_lng", "lng >= -180 AND lng <= 180")

    with op.batch_alter_table("admin_audit_logs") as batch_op:
        batch_op.create_index("ix_admin_audit_logs_action", ["action"], unique=False)
        batch_op.create_index("ix_admin_audit_logs_created_at", ["created_at"], unique=False)
        batch_op.create_index("ix_admin_audit_logs_entity", ["entity_type", "entity_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("admin_audit_logs") as batch_op:
        batch_op.drop_index("ix_admin_audit_logs_entity")
        batch_op.drop_index("ix_admin_audit_logs_created_at")
        batch_op.drop_index("ix_admin_audit_logs_action")

    with op.batch_alter_table("service_centers") as batch_op:
        batch_op.drop_constraint("ck_service_centers_lng", type_="check")
        batch_op.drop_constraint("ck_service_centers_lat", type_="check")
        batch_op.drop_index("ix_service_centers_city_state_type")
        batch_op.drop_index("ix_service_centers_lat_lng")

    with op.batch_alter_table("chat_messages") as batch_op:
        batch_op.drop_index("ix_chat_messages_conv_created")

    with op.batch_alter_table("chat_conversations") as batch_op:
        batch_op.drop_index("ix_chat_conversations_user_updated")
        batch_op.drop_index("ix_chat_conversations_guest_session_hash")
        batch_op.drop_column("guest_session_hash")

    with op.batch_alter_table("user_saved_services") as batch_op:
        batch_op.drop_constraint("uq_user_saved_service", type_="unique")
        batch_op.drop_constraint("fk_user_saved_services_service_id", type_="foreignkey")

    op.drop_index("ix_service_documents_document_id", table_name="service_documents")
    op.drop_table("service_documents")

    op.drop_index("ix_revoked_access_tokens_expires_at", table_name="revoked_access_tokens")
    op.drop_index("ix_revoked_access_tokens_user_id", table_name="revoked_access_tokens")
    op.drop_table("revoked_access_tokens")

    op.drop_index("ix_refresh_tokens_token_family", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_jti", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_supabase_uid")
        batch_op.drop_constraint("ck_users_role_valid", type_="check")
        batch_op.drop_column("last_login_at")
        batch_op.drop_column("avatar_url")
        batch_op.drop_column("auth_provider")
        batch_op.drop_column("supabase_uid")
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=False,
        )

