import asyncio
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx
from app.core.config import settings
from app.core.logging import logger

SLOT_ORDER: Tuple[str, str, str] = ("gemini_primary", "gemini_secondary", "grok")

# Failure types that temporarily place a slot on bounded cooldown to avoid repeated hangs
_COOLDOWN_ERROR_TYPES = frozenset(
    {
        "timeout",
        "connection_error",
        "provider_outage",
        "invalid_credentials",
        "invalid_model",
        "quota_exceeded",
        "rate_limit",
        "upstream_error",
        "invalid_upstream_response",
    }
)

_SECRET_SCRUB_PATTERNS = (
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE),
    re.compile(
        r"\b(sk-[A-Za-z0-9_\-]{10,}|gsk_[A-Za-z0-9_\-]{10,}|xai-[A-Za-z0-9_\-]{10,}|AIza[A-Za-z0-9_\-]{10,}|AQ\.[A-Za-z0-9_\-]{10,})"
    ),
    re.compile(r"([?&]key=)[^&\s]+", re.IGNORECASE),
)

_QUOTA_ERROR_MARKERS = (
    "insufficient_quota",
    "quota",
    "billing",
    "credit",
    "exceeded your current quota",
    "resource_exhausted",
)

_CREDENTIAL_ERROR_MARKERS = (
    "api key not valid",
    "api_key_invalid",
    "invalid api key",
    "incorrect api key",
    "invalid authentication",
    "unauthorized",
    "permission denied",
)

_MODEL_ERROR_MARKERS = (
    "model_not_found",
    "unknown model",
    "invalid model",
    "not found for api version",
    "not supported for generatecontent",
    "model does not exist",
    "deprecated model",
)


def sanitize_error_text(raw: str) -> str:
    """Scrub any bearer tokens, API keys, or query secrets from error strings."""
    cleaned = str(raw or "")
    for pattern in _SECRET_SCRUB_PATTERNS:
        if pattern.pattern.startswith("([?&]key=)"):
            cleaned = pattern.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned[:240]


@dataclass
class ProviderSlotStats:
    key_slot: str
    provider: str
    key_env_var: str
    priority: int
    success_count: int = 0
    failure_count: int = 0
    last_latency_ms: Optional[float] = None
    last_error_type: Optional[str] = None
    last_error_message: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    cooldown_until_monotonic: float = 0.0


@dataclass(frozen=True)
class AICompletionResult:
    content: str
    provider: str
    key_slot: str
    model: str
    latency_ms: float
    fallback_used: bool
    attempts: List[Dict[str, Any]] = field(default_factory=list)


class AINonRetryableRequestError(Exception):
    """Raised on malformed application payloads that must not fail over across slots."""

    def __init__(self, key_slot: str, message: str):
        super().__init__(message)
        self.key_slot = key_slot


class AIAllProvidersFailedError(Exception):
    """Raised when every configured AI slot failed or timed out."""

    def __init__(self, message: str, attempts: Optional[List[Dict[str, Any]]] = None):
        super().__init__(message)
        self.attempts = attempts or []


class _ProviderFailoverError(Exception):
    def __init__(self, key_slot: str, error_type: str, safe_message: str):
        super().__init__(safe_message)
        self.key_slot = key_slot
        self.error_type = error_type
        self.safe_message = safe_message


class AIProviderManager:
    """
    Centralized 3-credential AI orchestrator enforcing exact failover order:
      1. GEMINI_API_KEY_1 (gemini_primary)
      2. GEMINI_API_KEY_2 (gemini_secondary)
      3. GROK_API_KEY     (grok final fallback)
    """

    def __init__(self) -> None:
        self._stats: Dict[str, ProviderSlotStats] = self._build_initial_stats()

    @staticmethod
    def _build_initial_stats() -> Dict[str, ProviderSlotStats]:
        return {
            "gemini_primary": ProviderSlotStats(
                key_slot="gemini_primary",
                provider="gemini",
                key_env_var="GEMINI_API_KEY_1",
                priority=1,
            ),
            "gemini_secondary": ProviderSlotStats(
                key_slot="gemini_secondary",
                provider="gemini",
                key_env_var="GEMINI_API_KEY_2",
                priority=2,
            ),
            "grok": ProviderSlotStats(
                key_slot="grok",
                provider="grok",
                key_env_var="GROK_API_KEY",
                priority=3,
            ),
        }

    def reset_stats(self) -> None:
        self._stats = self._build_initial_stats()

    def _get_slot_config(self, key_slot: str) -> Tuple[str, str, str, str, str]:
        gemini_base = (
            settings.GEMINI_BASE_URL.strip()
            or "https://generativelanguage.googleapis.com/v1beta"
        )
        gemini_model = settings.GEMINI_MODEL.strip() or "gemini-3.8-flash"
        if gemini_model.startswith("models/"):
            gemini_model = gemini_model[len("models/") :]

        if key_slot == "gemini_primary":
            return (
                "gemini",
                "GEMINI_API_KEY_1",
                settings.GEMINI_API_KEY_1.strip(),
                gemini_base,
                gemini_model,
            )
        if key_slot == "gemini_secondary":
            return (
                "gemini",
                "GEMINI_API_KEY_2",
                settings.GEMINI_API_KEY_2.strip(),
                gemini_base,
                gemini_model,
            )
        if key_slot == "grok":
            return (
                "grok",
                "GROK_API_KEY",
                settings.GROK_API_KEY.strip(),
                settings.GROK_BASE_URL.strip() or "https://api.x.ai/v1",
                settings.GROK_MODEL.strip() or "grok-4.3",
            )
        raise ValueError(f"Unsupported AI slot: {key_slot}")

    def has_configured_provider(self) -> bool:
        return any(bool(self._get_slot_config(slot)[2]) for slot in SLOT_ORDER)

    def _classify_http_response(
        self, key_slot: str, provider: str, response: httpx.Response
    ) -> Exception:
        status_code = response.status_code
        body_lower = sanitize_error_text(response.text[:600]).lower()

        if status_code in (401, 403):
            return _ProviderFailoverError(
                key_slot,
                "invalid_credentials",
                f"Slot '{key_slot}' ({provider}) rejected credentials (HTTP {status_code}).",
            )

        if status_code == 402:
            return _ProviderFailoverError(
                key_slot,
                "quota_exceeded",
                f"Slot '{key_slot}' ({provider}) quota/credit exhausted (HTTP 402).",
            )

        if status_code == 404:
            return _ProviderFailoverError(
                key_slot,
                "invalid_model",
                f"Slot '{key_slot}' ({provider}) model endpoint not found (HTTP 404).",
            )

        if status_code == 429:
            err_type = (
                "quota_exceeded"
                if any(marker in body_lower for marker in _QUOTA_ERROR_MARKERS)
                else "rate_limit"
            )
            return _ProviderFailoverError(
                key_slot,
                err_type,
                f"Slot '{key_slot}' ({provider}) returned rate/quota limit (HTTP 429).",
            )

        if status_code in (408, 409) or status_code >= 500:
            err_type = "timeout" if status_code == 408 else "provider_outage"
            return _ProviderFailoverError(
                key_slot,
                err_type,
                f"Slot '{key_slot}' ({provider}) experienced a temporary server outage (HTTP {status_code}).",
            )

        if status_code in (400, 422):
            if any(marker in body_lower for marker in _CREDENTIAL_ERROR_MARKERS):
                return _ProviderFailoverError(
                    key_slot,
                    "invalid_credentials",
                    f"Slot '{key_slot}' ({provider}) reported invalid API key (HTTP {status_code}).",
                )
            if any(marker in body_lower for marker in _MODEL_ERROR_MARKERS) or (
                "model" in body_lower and ("not found" in body_lower or "invalid" in body_lower)
            ):
                return _ProviderFailoverError(
                    key_slot,
                    "invalid_model",
                    f"Slot '{key_slot}' ({provider}) reported unsupported or invalid model (HTTP {status_code}).",
                )
            if any(marker in body_lower for marker in _QUOTA_ERROR_MARKERS):
                return _ProviderFailoverError(
                    key_slot,
                    "quota_exceeded",
                    f"Slot '{key_slot}' ({provider}) reported quota exhaustion (HTTP {status_code}).",
                )
            return AINonRetryableRequestError(
                key_slot,
                f"Slot '{key_slot}' ({provider}) rejected malformed application payload (HTTP {status_code}).",
            )

        return _ProviderFailoverError(
            key_slot,
            "upstream_error",
            f"Slot '{key_slot}' ({provider}) returned unexpected status HTTP {status_code}.",
        )

    async def _call_gemini(
        self,
        client: httpx.AsyncClient,
        key_slot: str,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        prior_history: List[Any],
        user_query: str,
        request_timeout: Optional[httpx.Timeout] = None,
    ) -> str:
        model_path = model if model.startswith("models/") else f"models/{model}"
        endpoint = f"{base_url.rstrip('/')}/{model_path}:generateContent"

        contents: List[Dict[str, Any]] = []
        for msg in prior_history[-4:]:
            role = "user" if getattr(msg, "sender", "user") == "user" else "model"
            contents.append({"role": role, "parts": [{"text": getattr(msg, "content", "")}]})
        contents.append({"role": "user", "parts": [{"text": user_query}]})

        # Pass Gemini key via x-goog-api-key header (never query string)
        response = await client.post(
            endpoint,
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
            },
            json={
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "generationConfig": {
                    "temperature": 0.2,
                    "maxOutputTokens": 1000,
                },
            },
            timeout=request_timeout,
        )
        if response.status_code != 200:
            raise self._classify_http_response(key_slot, "gemini", response)

        try:
            data = response.json()
            candidates = data.get("candidates") or []
            if not candidates:
                raise ValueError("Missing candidates")
            parts = candidates[0].get("content", {}).get("parts") or []
            text_chunks = [str(p.get("text", "")) for p in parts if p.get("text")]
            content = "\n".join(text_chunks).strip()
        except Exception as exc:
            raise _ProviderFailoverError(
                key_slot,
                "invalid_upstream_response",
                f"Slot '{key_slot}' (gemini) returned a malformed or empty response payload.",
            ) from exc

        if not content:
            raise _ProviderFailoverError(
                key_slot,
                "invalid_upstream_response",
                f"Slot '{key_slot}' (gemini) returned no text candidates.",
            )
        return content

    async def _call_grok(
        self,
        client: httpx.AsyncClient,
        key_slot: str,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        prior_history: List[Any],
        user_query: str,
        request_timeout: Optional[httpx.Timeout] = None,
    ) -> str:
        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for msg in prior_history[-4:]:
            role = "user" if getattr(msg, "sender", "user") == "user" else "assistant"
            messages.append({"role": role, "content": getattr(msg, "content", "")})
        messages.append({"role": "user", "content": user_query})

        response = await client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 1000,
            },
            timeout=request_timeout,
        )
        if response.status_code != 200:
            raise self._classify_http_response(key_slot, "grok", response)

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except Exception as exc:
            raise _ProviderFailoverError(
                key_slot,
                "invalid_upstream_response",
                "Slot 'grok' returned a malformed completion payload.",
            ) from exc

        if not isinstance(content, str) or not content.strip():
            raise _ProviderFailoverError(
                key_slot,
                "invalid_upstream_response",
                "Slot 'grok' returned an empty completion response.",
            )
        return content.strip()

    async def generate_grounded_reply(
        self,
        system_prompt: str,
        prior_history: List[Any],
        user_query: str,
    ) -> AICompletionResult:
        """
        Execute deterministic failover with bounded per-slot and total deadlines:
          1. GEMINI_API_KEY_1 (gemini_primary)
          2. GEMINI_API_KEY_2 (gemini_secondary)
          3. GROK_API_KEY     (grok)
        Tracks per-slot latency/failures/cooldown and never logs API keys or prompts.
        """
        per_slot_timeout = max(float(settings.AI_TIMEOUT_SECONDS), 0.05)
        connect_timeout = max(float(getattr(settings, "AI_CONNECT_TIMEOUT_SECONDS", 3.0)), 0.05)
        total_deadline = max(float(getattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 16.0)), 0.05)
        cooldown_seconds = max(float(getattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 30.0)), 0.0)
        min_attempt_budget = min(0.15, total_deadline * 0.1)

        overall_deadline_mono = time.monotonic() + total_deadline
        attempts: List[Dict[str, Any]] = []
        any_configured = False

        async with httpx.AsyncClient(timeout=per_slot_timeout) as client:
            for idx, key_slot in enumerate(SLOT_ORDER):
                provider, key_env_var, api_key, base_url, model = self._get_slot_config(key_slot)
                stat = self._stats[key_slot]

                if not api_key:
                    attempts.append(
                        {
                            "key_slot": key_slot,
                            "provider": provider,
                            "model": model,
                            "status": "skipped",
                            "reason": "not_configured",
                        }
                    )
                    continue

                any_configured = True
                now_mono = time.monotonic()

                if cooldown_seconds > 0 and stat.cooldown_until_monotonic > now_mono:
                    cooldown_rem = round(stat.cooldown_until_monotonic - now_mono, 2)
                    logger.info(
                        f"Skipping unavailable AI slot during cooldown "
                        f"[slot={key_slot}, provider={provider}, cooldown_remaining_s={cooldown_rem}]"
                    )
                    attempts.append(
                        {
                            "key_slot": key_slot,
                            "provider": provider,
                            "model": model,
                            "status": "skipped",
                            "reason": "cooldown_active",
                            "cooldown_remaining_seconds": cooldown_rem,
                        }
                    )
                    continue

                remaining_deadline = overall_deadline_mono - now_mono
                if remaining_deadline <= min_attempt_budget:
                    rem_ms = round(max(remaining_deadline, 0.0) * 1000.0, 2)
                    logger.warning(
                        f"AI slot skipped due to overall deadline exhausted "
                        f"[slot={key_slot}, provider={provider}, remaining_ms={rem_ms}]"
                    )
                    stat.last_error_type = "deadline_exceeded"
                    stat.last_error_message = (
                        f"Skipped '{key_slot}' ({provider}) because overall AI deadline "
                        f"({total_deadline:.2f}s) elapsed."
                    )
                    attempts.append(
                        {
                            "key_slot": key_slot,
                            "provider": provider,
                            "model": model,
                            "status": "skipped",
                            "reason": "deadline_exceeded",
                        }
                    )
                    continue

                attempt_budget = min(per_slot_timeout, remaining_deadline)
                request_timeout = httpx.Timeout(
                    timeout=attempt_budget,
                    connect=min(connect_timeout, attempt_budget),
                    read=attempt_budget,
                    write=min(connect_timeout, attempt_budget),
                    pool=min(connect_timeout, attempt_budget),
                )

                started = time.monotonic()
                now = datetime.now(timezone.utc)
                stat.last_checked_at = now

                try:
                    if provider == "gemini":
                        coro = self._call_gemini(
                            client=client,
                            key_slot=key_slot,
                            base_url=base_url,
                            api_key=api_key,
                            model=model,
                            system_prompt=system_prompt,
                            prior_history=prior_history,
                            user_query=user_query,
                            request_timeout=request_timeout,
                        )
                    else:
                        coro = self._call_grok(
                            client=client,
                            key_slot=key_slot,
                            base_url=base_url,
                            api_key=api_key,
                            model=model,
                            system_prompt=system_prompt,
                            prior_history=prior_history,
                            user_query=user_query,
                            request_timeout=request_timeout,
                        )

                    content = await asyncio.wait_for(coro, timeout=attempt_budget)

                    latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                    stat.success_count += 1
                    stat.last_latency_ms = latency_ms
                    stat.last_error_type = None
                    stat.last_error_message = None
                    stat.last_success_at = now
                    stat.cooldown_until_monotonic = 0.0

                    logger.info(
                        f"AI completion succeeded [slot={key_slot}, provider={provider}, model={model}, "
                        f"latency_ms={latency_ms}, fallback_used={idx > 0}]"
                    )
                    attempts.append(
                        {
                            "key_slot": key_slot,
                            "provider": provider,
                            "model": model,
                            "status": "success",
                            "latency_ms": latency_ms,
                        }
                    )
                    return AICompletionResult(
                        content=content,
                        provider=provider,
                        key_slot=key_slot,
                        model=model,
                        latency_ms=latency_ms,
                        fallback_used=idx > 0,
                        attempts=attempts,
                    )
                except AINonRetryableRequestError as exc:
                    latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                    stat.failure_count += 1
                    stat.last_latency_ms = latency_ms
                    stat.last_error_type = "bad_request"
                    stat.last_error_message = sanitize_error_text(str(exc))
                    logger.error(
                        f"AI request rejected [slot={key_slot}, provider={provider}, model={model}, "
                        f"error_type=bad_request, latency_ms={latency_ms}]"
                    )
                    raise
                except (httpx.TimeoutException, asyncio.TimeoutError):
                    latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                    err_type = "timeout"
                    safe_msg = (
                        f"Slot '{key_slot}' ({provider}) timed out after {attempt_budget:.2f}s."
                    )
                except httpx.RequestError as exc:
                    latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                    err_type = "connection_error"
                    safe_msg = f"Slot '{key_slot}' ({provider}) connection failed ({type(exc).__name__})."
                except _ProviderFailoverError as exc:
                    latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                    err_type = exc.error_type
                    safe_msg = sanitize_error_text(exc.safe_message)

                stat.failure_count += 1
                stat.last_latency_ms = latency_ms
                stat.last_error_type = err_type
                stat.last_error_message = safe_msg
                if cooldown_seconds > 0 and err_type in _COOLDOWN_ERROR_TYPES:
                    stat.cooldown_until_monotonic = time.monotonic() + cooldown_seconds

                logger.warning(
                    f"AI slot failed [slot={key_slot}, key_env={key_env_var}, provider={provider}, "
                    f"model={model}, error_type={err_type}, latency_ms={latency_ms}]"
                )
                attempts.append(
                    {
                        "key_slot": key_slot,
                        "provider": provider,
                        "model": model,
                        "status": "failed",
                        "error_type": err_type,
                        "latency_ms": latency_ms,
                    }
                )

        if not any_configured:
            raise AIAllProvidersFailedError(
                "No AI providers are currently configured.", attempts=attempts
            )

        raise AIAllProvidersFailedError(
            "All configured AI assistance slots (Gemini Key 1, Gemini Key 2, Grok) are temporarily unavailable. Please try again shortly.",
            attempts=attempts,
        )

    def get_safe_status(self) -> Dict[str, Any]:
        """Return sanitized provider/key-slot telemetry safe for administrators."""
        providers_payload = []
        now_mono = time.monotonic()
        for key_slot in SLOT_ORDER:
            provider, key_env_var, api_key, _, model = self._get_slot_config(key_slot)
            stat = self._stats[key_slot]
            is_configured = bool(api_key)
            cooldown_rem = (
                round(max(stat.cooldown_until_monotonic - now_mono, 0.0), 2)
                if is_configured
                else 0.0
            )

            if not is_configured:
                state = "unconfigured"
            elif cooldown_rem > 0 or (
                stat.last_error_type
                and (
                    stat.last_success_at is None
                    or (
                        stat.last_checked_at
                        and stat.last_checked_at >= stat.last_success_at
                        and stat.last_error_type is not None
                    )
                )
            ):
                state = "degraded"
            elif stat.success_count > 0:
                state = "healthy"
            else:
                state = "idle"

            providers_payload.append(
                {
                    "key_slot": key_slot,
                    "provider": provider,
                    "key_env_var": key_env_var,
                    "priority": stat.priority,
                    "model": model,
                    "configured": is_configured,
                    "status": state,
                    "success_count": stat.success_count,
                    "failure_count": stat.failure_count,
                    "last_latency_ms": stat.last_latency_ms,
                    "last_error_type": stat.last_error_type,
                    "last_error_message": stat.last_error_message,
                    "last_checked_at": stat.last_checked_at,
                    "cooldown_remaining_seconds": cooldown_rem,
                }
            )

        return {
            "primary_provider": "gemini_primary",
            "fallback_chain": list(SLOT_ORDER),
            "timeout_seconds": settings.AI_TIMEOUT_SECONDS,
            "connect_timeout_seconds": getattr(settings, "AI_CONNECT_TIMEOUT_SECONDS", 3.0),
            "total_deadline_seconds": getattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 16.0),
            "cooldown_seconds": getattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 30.0),
            "providers": providers_payload,
        }


ai_provider_manager = AIProviderManager()
