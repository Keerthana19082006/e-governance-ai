import asyncio
import json
import logging
import time
import httpx
import pytest
from httpx import AsyncClient
from app.core.config import Settings, settings
from app.services import ai_provider_manager as pm_mod
from app.services.ai_provider_manager import ai_provider_manager

_ORIG_ASYNC_CLIENT = httpx.AsyncClient


def _enable_all_test_keys(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY_1", "AIzaTestKeyPrimary111")
    monkeypatch.setattr(settings, "GEMINI_API_KEY_2", "AIzaTestKeySecondary222")
    monkeypatch.setattr(
        settings, "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
    )
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")


def _install_mock_transport(monkeypatch, handler):
    transport = httpx.MockTransport(handler)

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return _ORIG_ASYNC_CLIENT(*args, **kwargs)

    monkeypatch.setattr(pm_mod.httpx, "AsyncClient", factory)


@pytest.mark.asyncio
async def test_gemini_primary_success_and_rag_context_preservation(
    client: AsyncClient, citizen_auth_headers: dict, admin_auth_headers: dict, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    seen_calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        seen_calls.append({"url": str(request.url), "headers": dict(request.headers), "body": body})
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": "Verified PAN guidance grounded in Form 49A."}]
                        }
                    }
                ]
            },
        )

    _install_mock_transport(monkeypatch, handler)

    res = await client.post(
        "/api/chatbot/query",
        json={"query": "What documents are needed for PAN Card in Chennai?", "language": "en"},
        headers=citizen_auth_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["answer"] == "Verified PAN guidance grounded in Form 49A."
    assert data["providerUsed"] == "gemini"
    assert data["keySlotUsed"] == "gemini_primary"
    assert data["modelUsed"] == "gemini-2.5-flash"
    assert data["fallbackUsed"] is False
    assert any(src["url"] == "https://onlineservices.nsdl.com" for src in data["sources"])

    # Only Gemini Primary Key 1 called cleanly via header (never URL query param)
    assert len(seen_calls) == 1
    req = seen_calls[0]
    assert "/v1beta/models/gemini-2.5-flash:generateContent" in req["url"]
    assert "key=" not in req["url"]
    assert req["headers"].get("x-goog-api-key") == "AIzaTestKeyPrimary111"

    # RAG DB context preserved strictly in systemInstruction
    sys_instruction = req["body"]["systemInstruction"]["parts"][0]["text"]
    assert "PAN Card Test Service" in sys_instruction
    assert "Form 49A" in sys_instruction
    assert "Aadhaar Card" in sys_instruction

    # Admin monitoring reports Gemini-only architecture with zero Grok/OpenAI & zero secrets
    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    assert status_res.status_code == 200
    status_payload = status_res.json()
    assert status_payload["primaryProvider"] == "gemini_primary"
    assert status_payload["fallbackChain"] == ["gemini_primary", "gemini_secondary"]
    assert [p["provider"] for p in status_payload["providers"]] == ["gemini", "gemini"]
    slot_1 = status_payload["providers"][0]
    assert slot_1["keySlot"] == "gemini_primary"
    assert slot_1["keyEnvVar"] == "GEMINI_API_KEY_1"
    assert slot_1["status"] == "healthy"
    assert slot_1["successCount"] == 1
    assert slot_1["lastLatencyMs"] is not None
    serialized = json.dumps(status_payload)
    assert "AIzaTestKeyPrimary111" not in serialized
    assert "openai" not in serialized.lower()
    assert "grok" not in serialized.lower()


@pytest.mark.asyncio
async def test_gemini_primary_rate_limit_falls_back_to_gemini_secondary(
    client: AsyncClient, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    seen_keys = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.x.ai":
            raise AssertionError("Grok must not be called when Gemini Key 2 succeeds")
        api_key = request.headers.get("x-goog-api-key")
        seen_keys.append(api_key)
        if api_key == "AIzaTestKeyPrimary111":
            return httpx.Response(429, json={"error": {"message": "Rate limit exceeded"}})
        if api_key == "AIzaTestKeySecondary222":
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [{"text": "Gemini Secondary Key PAN steps verified."}]
                            }
                        }
                    ]
                },
            )
        raise AssertionError("Unexpected API key")

    _install_mock_transport(monkeypatch, handler)

    res = await client.post(
        "/api/chatbot/message",
        json={"message": "PAN Card fee and steps", "language": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["providerUsed"] == "gemini"
    assert data["keySlotUsed"] == "gemini_secondary"
    assert data["providerUsed"] == "gemini"
    assert data["keySlotUsed"] == "gemini_secondary"
    assert data["modelUsed"] == "gemini-2.5-flash"
    assert data["fallbackUsed"] is True
    assert seen_keys == ["AIzaTestKeyPrimary111", "AIzaTestKeySecondary222"]

    snapshot = ai_provider_manager.get_safe_status()["providers"]
    assert len(snapshot) == 2
    assert snapshot[0]["failure_count"] == 1
    assert snapshot[0]["last_error_type"] == "rate_limit"
    assert snapshot[1]["success_count"] == 1


@pytest.mark.asyncio
async def test_gemini_key1_and_key2_fail_returns_503_and_never_calls_grok(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    # Even if a legacy GROK_API_KEY exists in process env, Grok must remain completely disabled
    monkeypatch.setenv("GROK_API_KEY", "xai-LegacyGrokSecretMustBeIgnored333")
    seen_slots = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.x.ai":
            raise AssertionError("Grok is disabled and must NEVER be called as fallback")
        if request.url.host == "generativelanguage.googleapis.com":
            key = request.headers.get("x-goog-api-key")
            if key == "AIzaTestKeyPrimary111":
                seen_slots.append("gemini_primary")
                return httpx.Response(
                    400,
                    json={"error": {"message": "API key not valid: AIzaTestKeyPrimary111"}},
                )
            if key == "AIzaTestKeySecondary222":
                seen_slots.append("gemini_secondary")
                return httpx.Response(
                    404,
                    json={"error": {"message": "models/gemini-2.5-flash is not found"}},
                )
        raise AssertionError(f"Unexpected request: {request.url}")

    _install_mock_transport(monkeypatch, handler)

    res = await client.post(
        "/api/chatbot/query",
        json={"query": "Aadhaar and PAN guidance", "language": "en"},
    )
    assert res.status_code == 503
    assert "unavailable" in res.json()["detail"].lower()
    assert "grok" not in res.json()["detail"].lower()
    assert seen_slots == ["gemini_primary", "gemini_secondary"]

    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    assert status_res.status_code == 200
    snapshot = {p["keySlot"]: p for p in status_res.json()["providers"]}
    assert snapshot["gemini_primary"]["lastErrorType"] == "invalid_credentials"
    assert snapshot["gemini_secondary"]["lastErrorType"] == "invalid_model"
    assert "grok" not in snapshot


@pytest.mark.asyncio
async def test_all_gemini_slots_fail_returns_503_with_no_fake_fallback_and_no_secret_logs(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch, caplog
):
    _enable_all_test_keys(monkeypatch)
    monkeypatch.setenv("GROK_API_KEY", "xai-TestGrokSecret333")
    attempts = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.x.ai":
            raise AssertionError("Grok is disabled and must never be attempted")
        if request.url.host == "generativelanguage.googleapis.com":
            key = request.headers.get("x-goog-api-key")
            if key == "AIzaTestKeyPrimary111":
                attempts.append("gemini_primary")
                return httpx.Response(
                    429,
                    json={"error": {"message": "RESOURCE_EXHAUSTED quota exceeded AIzaTestKeyPrimary111"}},
                )
            if key == "AIzaTestKeySecondary222":
                attempts.append("gemini_secondary")
                raise httpx.ReadTimeout("Gemini 2 timed out", request=request)
        raise AssertionError("Unexpected request")

    _install_mock_transport(monkeypatch, handler)

    with caplog.at_level(logging.DEBUG):
        res = await client.post(
            "/api/chatbot/query",
            json={"query": "PAN Card requirements", "language": "en"},
        )

    assert attempts == ["gemini_primary", "gemini_secondary"]
    assert res.status_code == 503
    detail = res.json()["detail"]
    assert "unavailable" in detail.lower()
    assert "grok" not in detail.lower()
    assert "AIzaTestKeyPrimary111" not in detail
    assert "AIzaTestKeySecondary222" not in detail
    assert "xai-TestGrokSecret333" not in detail

    assert "AIzaTestKeyPrimary111" not in caplog.text
    assert "AIzaTestKeySecondary222" not in caplog.text
    assert "xai-TestGrokSecret333" not in caplog.text

    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    assert status_res.status_code == 200
    slots = {p["keySlot"]: p for p in status_res.json()["providers"]}
    assert slots["gemini_primary"]["lastErrorType"] == "quota_exceeded"
    assert slots["gemini_secondary"]["lastErrorType"] == "timeout"
    assert "grok" not in slots
    assert all(s["failureCount"] == 1 for s in slots.values())


@pytest.mark.asyncio
async def test_non_retryable_malformed_request_and_invalid_model_errors(
    client: AsyncClient, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    seen_slots = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_slots.append(request.headers.get("x-goog-api-key") or "grok")
        return httpx.Response(
            400,
            json={"error": {"status": "INVALID_ARGUMENT", "message": "Invalid temperature parameter"}},
        )

    _install_mock_transport(monkeypatch, handler)

    res = await client.post(
        "/api/chatbot/message",
        json={"message": "PAN Card help", "language": "en"},
    )
    assert res.status_code == 502
    assert seen_slots == ["AIzaTestKeyPrimary111"]


def test_config_rejects_deprecated_and_wrong_provider_models():
    with pytest.raises(ValueError, match="deprecated"):
        Settings(GEMINI_MODEL="gemini-2.0-flash")

    with pytest.raises(ValueError, match="valid Gemini model"):
        Settings(GEMINI_MODEL="gpt-4o-mini")

    # Legacy unused GROK_* env settings are safely ignored without breaking startup
    cfg = Settings(GEMINI_MODEL="gemini-2.5-flash", GROK_API_KEY="xai-ignored", GROK_MODEL="grok-4.3")
    assert cfg.GEMINI_MODEL == "gemini-2.5-flash"
    assert not hasattr(cfg, "GROK_API_KEY")


@pytest.mark.asyncio
async def test_admin_ai_status_rbac_enforced(
    client: AsyncClient, citizen_auth_headers: dict
):
    assert (await client.get("/api/admin/ai-status")).status_code == 401
    assert (
        await client.get("/api/admin/ai-status", headers=citizen_auth_headers)
    ).status_code == 403


@pytest.mark.asyncio
async def test_sequential_timeouts_bounded_by_overall_deadline_and_return_503(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    monkeypatch.setattr(settings, "AI_CONNECT_TIMEOUT_SECONDS", 0.15)
    monkeypatch.setattr(settings, "AI_TIMEOUT_SECONDS", 0.25)
    monkeypatch.setattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 0.40)
    monkeypatch.setattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 30.0)

    seen_slots = []

    async def slow_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.x.ai":
            raise AssertionError("Grok is disabled and must never be called")
        if request.headers.get("x-goog-api-key") == "AIzaTestKeyPrimary111":
            seen_slots.append("gemini_primary")
        else:
            seen_slots.append("gemini_secondary")
        await asyncio.sleep(1.5)
        return httpx.Response(200, json={"candidates": []})

    _install_mock_transport(monkeypatch, slow_handler)

    started = time.monotonic()
    res = await client.post(
        "/api/chatbot/query",
        json={"query": "PAN Card application fee", "language": "en"},
    )
    elapsed = time.monotonic() - started

    assert res.status_code == 503
    assert "unavailable" in res.json()["detail"].lower()
    # Hard deadline prevented 2 x 1.5s blocking
    assert elapsed < 1.0
    assert seen_slots[0] == "gemini_primary"
    assert len(seen_slots) <= 2

    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    assert status_res.status_code == 200
    payload = status_res.json()
    assert payload["totalDeadlineSeconds"] == pytest.approx(0.40, abs=0.05)
    slots = {p["keySlot"]: p for p in payload["providers"]}
    assert slots["gemini_primary"]["lastErrorType"] == "timeout"
    assert slots["gemini_primary"]["cooldownRemainingSeconds"] > 0


@pytest.mark.asyncio
async def test_unavailable_provider_cooldown_avoids_repeated_timeout_wait(
    client: AsyncClient, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    monkeypatch.setattr(settings, "AI_CONNECT_TIMEOUT_SECONDS", 0.1)
    monkeypatch.setattr(settings, "AI_TIMEOUT_SECONDS", 0.18)
    monkeypatch.setattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 0.8)
    monkeypatch.setattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 0.25)

    primary_should_hang = True
    call_log = []

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "generativelanguage.googleapis.com":
            key = request.headers.get("x-goog-api-key")
            if key == "AIzaTestKeyPrimary111":
                call_log.append("gemini_primary")
                if primary_should_hang:
                    await asyncio.sleep(1.0)
                return httpx.Response(
                    200,
                    json={"candidates": [{"content": {"parts": [{"text": "Primary recovered cleanly."}]}}]},
                )
            if key == "AIzaTestKeySecondary222":
                call_log.append("gemini_secondary")
                return httpx.Response(
                    200,
                    json={"candidates": [{"content": {"parts": [{"text": "Secondary answered fast."}]}}]},
                )
        raise AssertionError("Grok should not be called when Gemini Secondary succeeds")

    _install_mock_transport(monkeypatch, handler)

    # 1. Primary hangs -> fails over to Secondary within ~0.18s
    res1 = await client.post("/api/chatbot/query", json={"query": "PAN Card", "language": "en"})
    assert res1.status_code == 200
    assert res1.json()["keySlotUsed"] == "gemini_secondary"
    assert call_log == ["gemini_primary", "gemini_secondary"]

    # 2. Immediate follow-up skips Primary during cooldown without blocking
    call_log.clear()
    t0 = time.monotonic()
    res2 = await client.post("/api/chatbot/query", json={"query": "PAN Card fees", "language": "en"})
    res2_elapsed = time.monotonic() - t0
    assert res2.status_code == 200
    assert res2.json()["keySlotUsed"] == "gemini_secondary"
    assert call_log == ["gemini_secondary"]
    assert res2_elapsed < 0.12

    # 3. After cooldown expires, Primary is probed again and recovers
    primary_should_hang = False
    await asyncio.sleep(0.3)
    call_log.clear()
    res3 = await client.post("/api/chatbot/query", json={"query": "PAN Card steps", "language": "en"})
    assert res3.status_code == 200
    assert res3.json()["keySlotUsed"] == "gemini_primary"
    assert res3.json()["answer"] == "Primary recovered cleanly."
    assert call_log == ["gemini_primary"]


@pytest.mark.asyncio
async def test_ten_gemini_key_rotation_and_returns_503_when_all_ten_exhausted(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch, caplog
):
    ten_keys = [f"AIzaTestTenSlotKey{i:02d}SecretValue" for i in range(1, 11)]
    for idx, key_val in enumerate(ten_keys, start=1):
        monkeypatch.setattr(settings, f"GEMINI_API_KEY_{idx}", key_val)
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setenv("GROK_API_KEY", "xai-TestDisabledFallbackSecret999")
    monkeypatch.setattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 25.0)
    monkeypatch.setattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 20.0)

    seen_keys = []
    fail_key_10 = False

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.x.ai":
            raise AssertionError("Grok is disabled and must never be called after 10 Gemini keys fail")
        if request.url.host == "generativelanguage.googleapis.com":
            key = request.headers.get("x-goog-api-key")
            seen_keys.append(key)
            if key == ten_keys[0]:
                return httpx.Response(
                    429,
                    headers={"Retry-After": "45"},
                    json={"error": {"message": f"RESOURCE_EXHAUSTED quota for {key}"}},
                )
            if key in ten_keys[1:9]:
                return httpx.Response(
                    429,
                    json={"error": {"message": "Rate limit exceeded"}},
                )
            if key == ten_keys[9]:
                if fail_key_10:
                    return httpx.Response(503, json={"error": "Upstream temporarily overloaded"})
                return httpx.Response(
                    200,
                    json={"candidates": [{"content": {"parts": [{"text": "Answered via Gemini Key 10."}]}}]},
                )
        raise AssertionError(f"Unexpected request URL: {request.url}")

    _install_mock_transport(monkeypatch, handler)

    # Phase 1: Keys 1..9 fail with 429, Key 10 succeeds cleanly in priority order
    with caplog.at_level(logging.DEBUG):
        res_k10 = await client.post(
            "/api/chatbot/query",
            json={"query": "What documents are needed for PAN Card?", "language": "en"},
        )
    assert res_k10.status_code == 200
    data_k10 = res_k10.json()
    assert data_k10["keySlotUsed"] == "gemini_10"
    assert data_k10["modelUsed"] == "gemini-2.5-flash"
    assert data_k10["fallbackUsed"] is True
    assert seen_keys == ten_keys

    # Verify Retry-After cooldown (>= 40s) was applied to Slot 1 and NO Grok or keys leaked
    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    assert status_res.status_code == 200
    status_payload = status_res.json()
    assert status_payload["configuredGeminiKeysCount"] == 10
    assert status_payload["fallbackChain"] == [
        "gemini_primary",
        "gemini_secondary",
        "gemini_3",
        "gemini_4",
        "gemini_5",
        "gemini_6",
        "gemini_7",
        "gemini_8",
        "gemini_9",
        "gemini_10",
    ]
    slot_1 = status_payload["providers"][0]
    assert slot_1["cooldownRemainingSeconds"] > 35.0

    # Phase 2: When Key 10 also fails, follow-up skips 1..9 in cooldown and returns safe 503 (no Grok)
    seen_keys.clear()
    fail_key_10 = True
    res_503 = await client.post(
        "/api/chatbot/query",
        json={"query": "PAN Card application form?", "language": "en"},
    )
    assert res_503.status_code == 503
    assert "unavailable" in res_503.json()["detail"].lower()
    assert seen_keys == [ten_keys[9]]

    dumped = json.dumps(status_payload) + res_503.text + caplog.text
    for secret in ten_keys + ["xai-TestDisabledFallbackSecret999"]:
        assert secret not in dumped


@pytest.mark.asyncio
async def test_missing_gemini_slots_skipped_and_revoked_key_locked_out(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch
):
    # Configure sparse keys: only 1, 4, and 8 (all others missing/empty)
    monkeypatch.setattr(settings, "GEMINI_API_KEY_1", "AIzaSparseRevokedKey111")
    monkeypatch.setattr(settings, "GEMINI_API_KEY_4", "AIzaSparseHealthyKey444")
    monkeypatch.setattr(settings, "GEMINI_API_KEY_8", "AIzaSparseBackupKey888")
    monkeypatch.setattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 5.0)
    monkeypatch.setattr(settings, "AI_INVALID_KEY_COOLDOWN_SECONDS", 3600.0)

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        key = request.headers.get("x-goog-api-key")
        seen.append(key)
        if key == "AIzaSparseRevokedKey111":
            return httpx.Response(403, json={"error": {"message": "API key revoked"}})
        if key == "AIzaSparseHealthyKey444":
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Served via sparse Key 4."}]}}]},
            )
        raise AssertionError(f"Unexpected call to key: {key}")

    _install_mock_transport(monkeypatch, handler)

    res1 = await client.post("/api/chatbot/query", json={"query": "PAN Card", "language": "en"})
    assert res1.status_code == 200
    assert res1.json()["keySlotUsed"] == "gemini_4"
    assert seen == ["AIzaSparseRevokedKey111", "AIzaSparseHealthyKey444"]

    # Immediate follow-up does NOT repeatedly retry revoked 403 key
    seen.clear()
    res2 = await client.post("/api/chatbot/query", json={"query": "PAN Card fee", "language": "en"})
    assert res2.status_code == 200
    assert res2.json()["keySlotUsed"] == "gemini_4"
    assert seen == ["AIzaSparseHealthyKey444"]

    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    slots = {p["keySlot"]: p for p in status_res.json()["providers"]}
    assert slots["gemini_primary"]["status"] == "invalid_key"
    assert slots["gemini_primary"]["cooldownRemainingSeconds"] > 3000.0
    assert "gemini_3" not in slots  # Missing/empty slots omitted from active execution

    # Replacing revoked Key 1 in env/settings clears lockout immediately
    monkeypatch.setattr(settings, "GEMINI_API_KEY_1", "AIzaSparseFreshReplacementKey111")
    seen.clear()

    def fresh_handler(request: httpx.Request) -> httpx.Response:
        key = request.headers.get("x-goog-api-key")
        seen.append(key)
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Recovered with fresh Key 1."}]}}]},
        )

    _install_mock_transport(monkeypatch, fresh_handler)
    res3 = await client.post("/api/chatbot/query", json={"query": "PAN Card", "language": "en"})
    assert res3.status_code == 200
    assert res3.json()["keySlotUsed"] == "gemini_primary"
    assert seen == ["AIzaSparseFreshReplacementKey111"]


@pytest.mark.asyncio
async def test_controlled_transient_5xx_retry_when_enabled(
    client: AsyncClient, monkeypatch
):
    monkeypatch.setattr(settings, "GEMINI_API_KEY_1", "AIzaTransientRetryKey111")
    monkeypatch.setattr(settings, "AI_TRANSIENT_RETRIES", 1)
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503, json={"error": "Brief upstream blip"})
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Recovered on transient retry."}]}}]},
        )

    _install_mock_transport(monkeypatch, handler)
    res = await client.post("/api/chatbot/query", json={"query": "PAN Card", "language": "en"})
    assert res.status_code == 200
    assert res.json()["answer"] == "Recovered on transient retry."
    assert calls == 2
