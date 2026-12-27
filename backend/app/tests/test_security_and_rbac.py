from types import SimpleNamespace
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from httpx import AsyncClient
from app.core import security
from app.core.config import Settings, settings
from app.core.rate_limit import rate_limiter


@pytest.mark.asyncio
async def test_register_cannot_self_assign_admin_role(client: AsyncClient):
    payload = {
        "name": "Attacker User",
        "email": "attacker@test.in",
        "password": "StrongPassword123!",
        "role": "admin",
    }
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_weak_password_rejected(client: AsyncClient):
    payload = {
        "name": "Weak Pass User",
        "email": "weak@test.in",
        "password": "password",
    }
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_refresh_token_cannot_authenticate_protected_routes(client: AsyncClient):
    login_res = await client.post(
        "/api/auth/login",
        json={"email": "citizen@test.gov.in", "password": "Citizen@123"},
    )
    assert login_res.status_code == 200
    refresh_token = login_res.json()["refreshToken"]

    me_res = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )
    assert me_res.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token_rotation_and_reuse_detection(client: AsyncClient):
    login_res = await client.post(
        "/api/auth/login",
        json={"email": "citizen@test.gov.in", "password": "Citizen@123"},
    )
    rt1 = login_res.json()["refreshToken"]

    # First refresh rotates rt1 -> rt2
    rot_res = await client.post("/api/auth/refresh", json={"refreshToken": rt1})
    assert rot_res.status_code == 200
    rt2 = rot_res.json()["refreshToken"]
    assert rt2 != rt1

    # Replaying old rt1 must fail AND revoke the entire token family (including rt2)
    replay_res = await client.post("/api/auth/refresh", json={"refreshToken": rt1})
    assert replay_res.status_code == 401

    family_revoked_res = await client.post("/api/auth/refresh", json={"refreshToken": rt2})
    assert family_revoked_res.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_active_access_and_refresh_tokens(client: AsyncClient):
    login_res = await client.post(
        "/api/auth/login",
        json={"email": "citizen@test.gov.in", "password": "Citizen@123"},
    )
    access_token = login_res.json()["token"]
    refresh_token = login_res.json()["refreshToken"]

    headers = {"Authorization": f"Bearer {access_token}"}
    assert (await client.get("/api/auth/me", headers=headers)).status_code == 200

    logout_res = await client.post(
        "/api/auth/logout",
        json={"refreshToken": refresh_token},
        headers=headers,
    )
    assert logout_res.status_code == 200

    # Revoked access token is immediately rejected
    assert (await client.get("/api/auth/me", headers=headers)).status_code == 401
    # Revoked refresh token cannot mint new access token
    assert (
        await client.post("/api/auth/refresh", json={"refreshToken": refresh_token})
    ).status_code == 401


@pytest.mark.asyncio
async def test_jwt_none_algorithm_and_wrong_audience_rejected(client: AsyncClient):
    none_token = jwt.encode(
        {"sub": "usr-admin-test", "role": "admin", "type": "access"},
        key="",
        algorithm="none",
    )
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {none_token}"})
    ).status_code == 401

    wrong_aud = jwt.encode(
        {
            "sub": "usr-admin-test",
            "type": "access",
            "jti": "testjti",
            "iss": settings.JWT_ISSUER,
            "aud": "wrong-audience",
            "iat": 1700000000,
            "exp": 9999999999,
        },
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {wrong_aud}"})
    ).status_code == 401


@pytest.mark.asyncio
async def test_supabase_google_oauth_jwks_sync_and_server_side_rbac(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch
):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    monkeypatch.setattr(settings, "SUPABASE_URL", "https://demo-proj.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_JWT_AUDIENCE", "authenticated")

    class FakeJWKClient:
        def get_signing_key_from_jwt(self, token: str):
            return SimpleNamespace(key=public_key)

    monkeypatch.setattr(security, "_get_jwks_client", lambda url: FakeJWKClient())

    # Even if user_metadata tries to claim role=admin, server MUST enforce citizen
    google_jwt = jwt.encode(
        {
            "sub": "sb-google-uid-999",
            "aud": "authenticated",
            "iss": "https://demo-proj.supabase.co/auth/v1",
            "role": "authenticated",
            "email": "google.citizen@example.com",
            "email_verified": True,
            "app_metadata": {"provider": "google"},
            "user_metadata": {"full_name": "Google Citizen", "role": "admin"},
            "iat": 1700000000,
            "exp": 9999999999,
        },
        private_key,
        algorithm="RS256",
    )

    sync_res = await client.post(
        "/api/auth/supabase/sync",
        headers={"Authorization": f"Bearer {google_jwt}"},
    )
    assert sync_res.status_code == 200
    synced_user = sync_res.json()
    assert synced_user["email"] == "google.citizen@example.com"
    assert synced_user["authProvider"] == "google"
    assert synced_user["role"] == "citizen"

    # Citizen cannot access admin routes or promote themselves
    sb_headers = {"Authorization": f"Bearer {google_jwt}"}
    assert (await client.get("/api/admin/stats", headers=sb_headers)).status_code == 403
    assert (
        await client.patch(
            f"/api/admin/users/{synced_user['id']}/role",
            json={"role": "admin"},
            headers=sb_headers,
        )
    ).status_code == 403

    # Trusted admin promotes user; audit log is recorded atomically
    promote_res = await client.patch(
        f"/api/admin/users/{synced_user['id']}/role",
        json={"role": "admin"},
        headers=admin_auth_headers,
    )
    assert promote_res.status_code == 200
    assert promote_res.json()["role"] == "admin"

    # Now Google user has server-verified admin access
    assert (await client.get("/api/admin/stats", headers=sb_headers)).status_code == 200

    # Admin cannot self-demote or deactivate self
    self_demote = await client.patch(
        "/api/admin/users/usr-admin-test/role",
        json={"role": "citizen"},
        headers=admin_auth_headers,
    )
    assert self_demote.status_code == 400

    self_deactivate = await client.patch(
        "/api/admin/users/usr-admin-test/status",
        json={"isActive": False},
        headers=admin_auth_headers,
    )
    assert self_deactivate.status_code == 400


@pytest.mark.asyncio
async def test_auth_rate_limiting_enforced(client: AsyncClient):
    rate_limiter.clear()
    for _ in range(settings.AUTH_RATE_LIMIT_PER_MINUTE):
        res = await client.post(
            "/api/auth/login",
            json={"email": "citizen@test.gov.in", "password": "WrongPassword!"},
        )
        assert res.status_code == 401

    throttled = await client.post(
        "/api/auth/login",
        json={"email": "citizen@test.gov.in", "password": "WrongPassword!"},
    )
    assert throttled.status_code == 429


def test_production_settings_validation_rejects_unsafe_defaults():
    # SQLite rejected in production
    with pytest.raises(ValueError, match="SQLite"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 40,
            DATABASE_URL="sqlite+aiosqlite:///./egov.db",
            CORS_ORIGINS=["https://civic.example.gov.in"],
        )

    # Wildcard CORS rejected in production
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 40,
            DATABASE_URL="postgresql+asyncpg://postgres:pw@db.proj.supabase.co:5432/postgres",
            CORS_ORIGINS=["*"],
        )

    # Localhost CORS or empty CORS rejected in production (no localhost defaults)
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 40,
            DATABASE_URL="postgresql+asyncpg://postgres:pw@db.proj.supabase.co:5432/postgres",
        )

    with pytest.raises(ValueError, match="localhost"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 40,
            DATABASE_URL="postgresql+asyncpg://postgres:pw@db.proj.supabase.co:5432/postgres",
            CORS_ORIGINS=["http://localhost:5173"],
        )

    with pytest.raises(ValueError, match="localhost"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 40,
            DATABASE_URL="postgresql+asyncpg://postgres:pw@localhost:5432/postgres",
            CORS_ORIGINS=["https://civic.example.gov.in"],
        )

    # Placeholder secret rejected in production
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="supersecret-egov-jwt-signing-key-production-ready-2026",
            DATABASE_URL="postgresql+asyncpg://postgres:pw@db.proj.supabase.co:5432/postgres",
            CORS_ORIGINS=["https://civic.example.gov.in"],
        )


@pytest.mark.asyncio
async def test_supabase_google_oauth_es256_returning_user_and_logout_revocation(
    client: AsyncClient, monkeypatch
):
    ec_private_key = ec.generate_private_key(ec.SECP256R1())
    ec_public_key = ec_private_key.public_key()

    monkeypatch.setattr(settings, "SUPABASE_URL", "https://demo-es256.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_JWT_AUDIENCE", "authenticated")

    class FakeECJWKClient:
        def get_signing_key_from_jwt(self, token: str):
            return SimpleNamespace(key=ec_public_key)

    monkeypatch.setattr(security, "_get_jwks_client", lambda url: FakeECJWKClient())

    # 1. Expired ES256 Supabase token must be rejected cleanly
    expired_token = jwt.encode(
        {
            "sub": "sb-es256-uid-1",
            "aud": "authenticated",
            "iss": "https://demo-es256.supabase.co/auth/v1",
            "role": "authenticated",
            "email": "es256.user@gmail.com",
            "session_id": "sess-expired-1",
            "iat": 1700000000,
            "exp": 1700000100,
        },
        ec_private_key,
        algorithm="ES256",
    )
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    ).status_code == 401

    # 2. First-time login with valid ES256 Google token creates single citizen record
    valid_token = jwt.encode(
        {
            "sub": "sb-es256-uid-1",
            "aud": "authenticated",
            "iss": "https://demo-es256.supabase.co/auth/v1",
            "role": "authenticated",
            "email": "es256.user@gmail.com",
            "session_id": "sess-live-es256-1",
            "email_verified": True,
            "app_metadata": {"provider": "google"},
            "user_metadata": {
                "full_name": "Ananya Sharma",
                "avatar_url": "https://lh3.googleusercontent.com/avatar1.png",
            },
            "iat": 1700000000,
            "exp": 9999999999,
        },
        ec_private_key,
        algorithm="ES256",
    )
    headers = {"Authorization": f"Bearer {valid_token}"}
    first_sync = await client.post("/api/auth/supabase/sync", headers=headers)
    assert first_sync.status_code == 200
    first_user = first_sync.json()
    assert first_user["role"] == "citizen"
    assert first_user["authProvider"] == "google"
    assert first_user["avatarUrl"] == "https://lh3.googleusercontent.com/avatar1.png"

    # Update profile state & phone as user
    upd = await client.put(
        "/api/users/me",
        json={"phone": "+919876543210", "state": "Karnataka"},
        headers=headers,
    )
    assert upd.status_code == 200

    # 3. Returning user login preserves existing user ID, role, phone, and state (no duplicates)
    second_sync = await client.post("/api/auth/supabase/sync", headers=headers)
    assert second_sync.status_code == 200
    returning_user = second_sync.json()
    assert returning_user["id"] == first_user["id"]
    assert returning_user["role"] == "citizen"
    assert returning_user["phone"] == "+919876543210"
    assert returning_user["state"] == "Karnataka"

    # 4. Logout revokes Supabase session_id on backend immediately
    logout_res = await client.post("/api/auth/logout", json={}, headers=headers)
    assert logout_res.status_code == 200
    assert (await client.get("/api/auth/me", headers=headers)).status_code == 401


