from types import SimpleNamespace
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from httpx import ASGITransport, AsyncClient
from app.core import security
from app.core.config import Settings, settings
from app.main import app
from app.services.auth_service import AuthService


def _mint_es256_google_jwt(
    private_key,
    *,
    sub: str,
    email: str,
    issuer: str,
    name: str = "Google User",
    role_claim: str = "citizen",
) -> str:
    return jwt.encode(
        {
            "sub": sub,
            "aud": "authenticated",
            "iss": issuer,
            "role": "authenticated",
            "email": email,
            "session_id": f"sess-{sub}",
            "email_verified": True,
            "app_metadata": {"provider": "google"},
            "user_metadata": {"full_name": name, "role": role_claim},
            "iat": 1700000000,
            "exp": 9999999999,
        },
        private_key,
        algorithm="ES256",
    )


@pytest.mark.asyncio
async def test_cors_preflight_allows_localhost_5173_and_blocks_unknown_origin(client: AsyncClient):
    preflight_ok = await client.options(
        "/api/auth/supabase/sync",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )
    assert preflight_ok.status_code == 200
    assert preflight_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert preflight_ok.headers.get("access-control-allow-credentials") == "true"
    allowed_headers = preflight_ok.headers.get("access-control-allow-headers", "").lower()
    assert "authorization" in allowed_headers
    assert "content-type" in allowed_headers

    preflight_bad = await client.options(
        "/api/auth/supabase/sync",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )
    assert preflight_bad.status_code == 400
    assert preflight_bad.headers.get("access-control-allow-origin") is None


@pytest.mark.asyncio
async def test_cors_headers_preserved_on_200_401_and_unhandled_500(
    client: AsyncClient, monkeypatch
):
    allowed_origin = "http://localhost:5173"
    disallowed_origin = "https://untrusted.example"

    # 1. HTTP 200
    res_200 = await client.get("/api/health", headers={"Origin": allowed_origin})
    assert res_200.status_code == 200
    assert res_200.headers.get("access-control-allow-origin") == allowed_origin
    assert res_200.headers.get("access-control-allow-credentials") == "true"
    assert res_200.headers.get("x-request-id")

    res_200_bad = await client.get("/api/health", headers={"Origin": disallowed_origin})
    assert res_200_bad.status_code == 200
    assert res_200_bad.headers.get("access-control-allow-origin") is None

    # 2. HTTP 401 (missing Authorization)
    res_401 = await client.post("/api/auth/supabase/sync", headers={"Origin": allowed_origin})
    assert res_401.status_code == 401
    assert res_401.headers.get("access-control-allow-origin") == allowed_origin
    assert res_401.headers.get("access-control-allow-credentials") == "true"
    assert res_401.json()["detail"] == "Authentication credentials were not provided."
    assert res_401.json()["requestId"]

    res_401_bad = await client.post(
        "/api/auth/supabase/sync", headers={"Origin": disallowed_origin}
    )
    assert res_401_bad.status_code == 401
    assert res_401_bad.headers.get("access-control-allow-origin") is None

    # 3. Unhandled HTTP 500 inside /api/auth/supabase/sync must still preserve CORS & sanitize details
    ec_private = ec.generate_private_key(ec.SECP256R1())
    ec_public = ec_private.public_key()
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://cors-500-test.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_JWT_AUDIENCE", "authenticated")
    monkeypatch.setattr(
        security,
        "_get_jwks_client",
        lambda _url: SimpleNamespace(get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=ec_public)),
    )

    async def broken_sync(*args, **kwargs):
        raise RuntimeError("INTERNAL_SECRET_DO_NOT_LEAK_DB_DSN")

    monkeypatch.setattr(AuthService, "sync_supabase_user", broken_sync)

    token = _mint_es256_google_jwt(
        ec_private,
        sub="sb-crash-1",
        email="crash@example.com",
        issuer="https://cors-500-test.supabase.co/auth/v1",
    )

    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://127.0.0.1:8000",
    ) as err_client:
        res_500 = await err_client.post(
            "/api/auth/supabase/sync",
            headers={"Origin": allowed_origin, "Authorization": f"Bearer {token}"},
        )
        assert res_500.status_code == 500
        assert res_500.headers.get("access-control-allow-origin") == allowed_origin
        assert res_500.headers.get("access-control-allow-credentials") == "true"
        assert res_500.headers.get("x-request-id")
        body = res_500.json()
        assert body["detail"] == "An internal server error occurred."
        assert body["requestId"]
        assert "INTERNAL_SECRET" not in res_500.text
        assert "Traceback" not in res_500.text

        res_500_bad = await err_client.post(
            "/api/auth/supabase/sync",
            headers={"Origin": disallowed_origin, "Authorization": f"Bearer {token}"},
        )
        assert res_500_bad.status_code == 500
        assert res_500_bad.headers.get("access-control-allow-origin") is None


@pytest.mark.asyncio
async def test_supabase_sync_missing_and_invalid_jwt_and_admin_role_preservation(
    client: AsyncClient, monkeypatch
):
    # Missing Authorization header
    missing_res = await client.post("/api/auth/supabase/sync")
    assert missing_res.status_code == 401

    # Invalid JWT signature / malformed token
    invalid_res = await client.post(
        "/api/auth/supabase/sync",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert invalid_res.status_code == 401
    assert "validate credentials" in invalid_res.json()["detail"].lower()

    # Valid ES256 token matching existing admin@test.gov.in preserves server-side admin role
    ec_private = ec.generate_private_key(ec.SECP256R1())
    ec_public = ec_private.public_key()
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://sync-admin-test.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_JWT_AUDIENCE", "authenticated")
    monkeypatch.setattr(
        security,
        "_get_jwks_client",
        lambda _url: SimpleNamespace(get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=ec_public)),
    )

    admin_google_jwt = _mint_es256_google_jwt(
        ec_private,
        sub="sb-existing-admin-uid",
        email="admin@test.gov.in",
        issuer="https://sync-admin-test.supabase.co/auth/v1",
        name="Test Admin",
        role_claim="citizen",
    )
    res_admin = await client.post(
        "/api/auth/supabase/sync",
        headers={"Authorization": f"Bearer {admin_google_jwt}"},
    )
    assert res_admin.status_code == 200
    assert res_admin.json()["id"] == "usr-admin-test"
    assert res_admin.json()["role"] == "admin"


def test_settings_cors_validation_rejects_wildcard_and_invalid_origins():
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        Settings(ENVIRONMENT="development", CORS_ORIGINS=["*"])

    with pytest.raises(ValueError, match="Invalid origin"):
        Settings(ENVIRONMENT="development", CORS_ORIGINS=["ftp://localhost:5173"])

    with pytest.raises(ValueError, match="must not include path"):
        Settings(ENVIRONMENT="development", CORS_ORIGINS=["http://localhost:5173/auth"])

    normalized = Settings(
        ENVIRONMENT="development",
        CORS_ORIGINS='["http://localhost:5173/", "http://127.0.0.1:5173"]',
    )
    assert normalized.CORS_ORIGINS == ["http://localhost:5173", "http://127.0.0.1:5173"]

