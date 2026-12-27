from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import getpass
import os
from types import SimpleNamespace
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import get_password_hash, verify_password
from app.db import reset_admin_password as reset_mod
from app.db.reset_admin_password import (
    ADMIN_RESET_PASSWORD_ENV,
    TARGET_ADMIN_EMAIL,
    TARGET_ADMIN_ID,
    _consume_password_input,
    _run_cli_reset,
    reset_admin_password_in_db,
)
from app.models.audit import AdminAuditLog
from app.models.user import RefreshToken, User


@pytest.mark.asyncio
async def test_reset_admin_password_strict_guards_audit_and_login(
    db_session: AsyncSession, client: AsyncClient
):
    old_hash = get_password_hash("OldAdminPass1!")
    primary_admin = User(
        id=TARGET_ADMIN_ID,
        name="Primary Admin",
        email=TARGET_ADMIN_EMAIL,
        hashed_password=old_hash,
        role="admin",
        auth_provider="email",
        is_active=True,
    )
    google_citizen = User(
        id="usr-google-citizen",
        name="Google Citizen",
        email="citizen.oauth@gmail.com",
        hashed_password=None,
        role="citizen",
        auth_provider="google",
        supabase_uid="sb-uid-immutable",
        is_active=True,
    )
    db_session.add_all([primary_admin, google_citizen])
    await db_session.flush()

    stale_rt = RefreshToken(
        user_id=TARGET_ADMIN_ID,
        jti="stale-admin-rt-jti",
        token_family="fam-admin-old",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add(stale_rt)
    await db_session.commit()

    # 1. Weak password must be rejected without changing stored hash
    with pytest.raises(ValueError, match="Password must be"):
        await reset_admin_password_in_db(db_session, "weak")
    await db_session.refresh(primary_admin)
    assert primary_admin.hashed_password == old_hash

    # 2. Non-admin role on target ID/email must be rejected cleanly
    primary_admin.role = "citizen"
    await db_session.commit()
    with pytest.raises(PermissionError, match="role='admin'"):
        await reset_admin_password_in_db(db_session, "RotatedAdmin99!")
    primary_admin.role = "admin"
    await db_session.commit()

    # 3. Valid reset updates ONLY hashed_password ($2b$12$), revokes old RTs, and audits safely
    new_secret = "RotatedAdmin99!"
    await reset_admin_password_in_db(db_session, new_secret)

    await db_session.refresh(primary_admin)
    await db_session.refresh(stale_rt)
    await db_session.refresh(google_citizen)

    assert primary_admin.id == TARGET_ADMIN_ID
    assert primary_admin.email == TARGET_ADMIN_EMAIL
    assert primary_admin.role == "admin"
    assert primary_admin.is_active is True
    assert primary_admin.supabase_uid is None
    assert primary_admin.hashed_password is not None
    assert primary_admin.hashed_password.startswith("$2b$12$")
    assert verify_password(new_secret, primary_admin.hashed_password)
    assert not verify_password("OldAdminPass1!", primary_admin.hashed_password)
    assert stale_rt.revoked_at is not None

    # Citizen & Google OAuth accounts untouched
    assert google_citizen.role == "citizen"
    assert google_citizen.hashed_password is None
    assert google_citizen.supabase_uid == "sb-uid-immutable"

    # Audit log contains PASSWORD_RESET without leaking password or hash
    logs_res = await db_session.execute(
        select(AdminAuditLog).where(
            AdminAuditLog.action == "PASSWORD_RESET",
            AdminAuditLog.entity_id == TARGET_ADMIN_ID,
        )
    )
    audit_entry = logs_res.scalars().first()
    assert audit_entry is not None
    assert audit_entry.admin_email == TARGET_ADMIN_EMAIL
    serialized_details = str(audit_entry.details)
    assert new_secret not in serialized_details
    assert primary_admin.hashed_password not in serialized_details

    # 4. Login endpoint accepts new password and rejects old password
    old_login = await client.post(
        "/api/auth/login",
        json={"email": TARGET_ADMIN_EMAIL, "password": "OldAdminPass1!"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/auth/login",
        json={"email": TARGET_ADMIN_EMAIL, "password": new_secret},
    )
    assert new_login.status_code == 200
    assert new_login.json()["user"]["role"] == "admin"


@pytest.mark.asyncio
async def test_cli_env_var_mode_removes_env_and_preserves_getpass_default(
    db_session: AsyncSession, monkeypatch, capsys
):
    old_hash = get_password_hash("OldAdminPass1!")
    primary_admin = User(
        id=TARGET_ADMIN_ID,
        name="Primary Admin",
        email=TARGET_ADMIN_EMAIL,
        hashed_password=old_hash,
        role="admin",
        auth_provider="email",
        is_active=True,
    )
    db_session.add(primary_admin)
    await db_session.commit()

    @asynccontextmanager
    async def fake_session_cm():
        yield db_session

    async def noop_dispose():
        return None

    monkeypatch.setattr(reset_mod, "AsyncSessionLocal", fake_session_cm)
    monkeypatch.setattr(reset_mod, "engine", SimpleNamespace(dispose=noop_dispose))

    # 1. Weak ADMIN_RESET_PASSWORD must fail cleanly AND be removed from os.environ
    monkeypatch.setenv(ADMIN_RESET_PASSWORD_ENV, "weak")
    monkeypatch.setattr(
        getpass,
        "getpass",
        lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("getpass should not be called")),
    )
    rc_weak = await _run_cli_reset()
    assert rc_weak == 1
    assert ADMIN_RESET_PASSWORD_ENV not in os.environ

    # 2. Valid ADMIN_RESET_PASSWORD resets hash, audits mechanism, removes env, never prints secret
    secret_pwd = "EnvPastedPass2026!"
    monkeypatch.setenv(ADMIN_RESET_PASSWORD_ENV, secret_pwd)
    rc_ok = await _run_cli_reset()
    assert rc_ok == 0
    assert ADMIN_RESET_PASSWORD_ENV not in os.environ

    captured = capsys.readouterr()
    assert secret_pwd not in captured.out
    assert secret_pwd not in captured.err

    await db_session.refresh(primary_admin)
    assert verify_password(secret_pwd, primary_admin.hashed_password)

    audit_res = await db_session.execute(
        select(AdminAuditLog).where(
            AdminAuditLog.action == "PASSWORD_RESET",
            AdminAuditLog.entity_id == TARGET_ADMIN_ID,
        )
    )
    audit_row = audit_res.scalars().first()
    assert audit_row is not None
    assert audit_row.details.get("mechanism") == "backend_cli_env"
    assert secret_pwd not in str(audit_row.details)

    # 3. Default mode falls back to getpass when ADMIN_RESET_PASSWORD is absent
    os.environ.pop(ADMIN_RESET_PASSWORD_ENV, None)
    prompts = iter(["FallbackPass99!", "FallbackPass99!"])
    monkeypatch.setattr(getpass, "getpass", lambda _prompt="": next(prompts))
    pwd, mechanism = _consume_password_input()
    assert pwd == "FallbackPass99!"
    assert mechanism == "backend_cli_getpass"


