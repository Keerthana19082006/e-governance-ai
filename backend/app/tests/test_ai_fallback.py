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
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-3.8-flash")
    monkeypatch.setattr(settings, "GROK_API_KEY", "xai-TestGrokSecret333")
    monkeypatch.setattr(settings, "GROK_BASE_URL", "https://api.x.ai/v1")
    monkeypatch.setattr(settings, "GROK_MODEL", "grok-4.3")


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
    assert data["modelUsed"] == "gemini-3.8-flash"
    assert data["fallbackUsed"] is False
    assert any(src["url"] == "https://onlineservices.nsdl.com" for src in data["sources"])

    # Only Gemini Primary Key 1 called cleanly via header (never URL query param)
    assert len(seen_calls) == 1
    req = seen_calls[0]
    assert "/v1beta/models/gemini-3.8-flash:generateContent" in req["url"]
    assert "key=" not in req["url"]
    assert req["headers"].get("x-goog-api-key") == "AIzaTestKeyPrimary111"

    # RAG DB context preserved strictly in systemInstruction
    sys_instruction = req["body"]["systemInstruction"]["parts"][0]["text"]
    assert "PAN Card Test Service" in sys_instruction
    assert "Form 49A" in sys_instruction
    assert "Aadhaar Card" in sys_instruction

    # Admin monitoring reports exact 3-slot architecture with zero OpenAI & zero secrets
    status_res = await client.get("/api/admin/ai-status", headers=admin_auth_headers)
    assert status_res.status_code == 200
    status_payload = status_res.json()
    assert status_payload["primaryProvider"] == "gemini_primary"
    assert status_payload["fallbackChain"] == ["gemini_primary", "gemini_secondary", "grok"]
    assert [p["provider"] for p in status_payload["providers"]] == ["gemini", "gemini", "grok"]
    slot_1 = status_payload["providers"][0]
    assert slot_1["keySlot"] == "gemini_primary"
    assert slot_1["keyEnvVar"] == "GEMINI_API_KEY_1"
    assert slot_1["status"] == "healthy"
    assert slot_1["successCount"] == 1
    assert slot_1["lastLatencyMs"] is not None
    serialized = json.dumps(status_payload)
    assert "AIzaTestKeyPrimary111" not in serialized
    assert "openai" not in serialized.lower()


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
    assert data["modelUsed"] == "gemini-3.8-flash"
    assert data["fallbackUsed"] is True
    assert seen_keys == ["AIzaTestKeyPrimary111", "AIzaTestKeySecondary222"]

    snapshot = ai_provider_manager.get_safe_status()["providers"]
    assert snapshot[0]["failure_count"] == 1
    assert snapshot[0]["last_error_type"] == "rate_limit"
    assert snapshot[1]["success_count"] == 1
    assert snapshot[2]["success_count"] == 0


@pytest.mark.asyncio
async def test_gemini_key1_and_key2_fail_with_invalid_key_and_invalid_model_falls_back_to_grok(
    client: AsyncClient, monkeypatch
):
    _enable_all_test_keys(monkeypatch)
    seen_slots = []

    def handler(request: httpx.Request) -> httpx.Response:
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
                    json={"error": {"message": "models/gemini-3.8-flash is not found"}},
                )
        if request.url.host == "api.x.ai":
            seen_slots.append("grok")
            assert request.headers.get("authorization") == "Bearer xai-TestGrokSecret333"
            body = json.loads(request.content.decode("utf-8"))
            assert body["model"] == "grok-4.3"
            assert "PAN Card Test Service" in body["messages"][0]["content"]
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "Grok grounded response for Aadhaar & PAN."}}]},
            )
        raise AssertionError(f"Unexpected request: {request.url}")

    _install_mock_transport(monkeypatch, handler)

    res = await client.post(
        "/api/chatbot/query",
        json={"query": "Aadhaar and PAN guidance", "language": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["providerUsed"] == "grok"
    assert data["keySlotUsed"] == "grok"
    assert data["modelUsed"] == "grok-4.3"
    assert data["fallbackUsed"] is True
    assert "Grok grounded response" in data["answer"]
    assert seen_slots == ["gemini_primary", "gemini_secondary", "grok"]

    snapshot = {p["key_slot"]: p for p in ai_provider_manager.get_safe_status()["providers"]}
    assert snapshot["gemini_primary"]["last_error_type"] == "invalid_credentials"
    assert snapshot["gemini_secondary"]["last_error_type"] == "invalid_model"
    assert snapshot["grok"]["success_count"] == 1


@pytest.mark.asyncio
async def test_all_three_slots_fail_returns_503_with_no_fake_fallback_and_no_secret_logs(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch, caplog
):
    _enable_all_test_keys(monkeypatch)
    attempts = []

    def handler(request: httpx.Request) -> httpx.Response:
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
        if request.url.host == "api.x.ai":
            attempts.append("grok")
            return httpx.Response(
                503, json={"error": "Bearer xai-TestGrokSecret333 server outage"}
            )
        raise AssertionError("Unexpected request")

    _install_mock_transport(monkeypatch, handler)

    with caplog.at_level(logging.DEBUG):
        res = await client.post(
            "/api/chatbot/query",
            json={"query": "PAN Card requirements", "language": "en"},
        )

    assert attempts == ["gemini_primary", "gemini_secondary", "grok"]
    assert res.status_code == 503
    detail = res.json()["detail"]
    assert "unavailable" in detail.lower()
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
    assert slots["grok"]["lastErrorType"] == "provider_outage"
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

    with pytest.raises(ValueError, match="valid xAI Grok model"):
        Settings(GROK_MODEL="gpt-4o-mini")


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
            seen_slots.append("grok")
        elif request.headers.get("x-goog-api-key") == "AIzaTestKeyPrimary111":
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
    # Hard deadline prevented 3 x 1.5s (or 3 x per-slot) blocking
    assert elapsed < 1.0
    assert seen_slots[0] == "gemini_primary"
    assert len(seen_slots) <= 3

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
