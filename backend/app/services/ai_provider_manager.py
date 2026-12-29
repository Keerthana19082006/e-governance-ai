import asyncio
import hashlib
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple
import httpx
from app.core.config import settings
from app.core.logging import logger

MAX_GEMINI_SLOTS = 10


def gemini_slot_name(index: int) -> str:
    if index == 1:
        return "gemini_primary"
    if index == 2:
        return "gemini_secondary"
    return f"gemini_{index}"


SLOT_ORDER: Tuple[str, ...] = tuple(
    gemini_slot_name(i) for i in range(1, MAX_GEMINI_SLOTS + 1)
)

_TRANSIENT_COOLDOWN_ERRORS = frozenset(
    {
        "timeout",
        "connection_error",
        "provider_outage",
        "quota_exceeded",
        "rate_limit",
        "upstream_error",
        "invalid_upstream_response",
        "invalid_model",
    }
)

_RETRYABLE_SAME_SLOT_ERRORS = frozenset({"timeout", "connection_error", "provider_outage"})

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
    "revoked",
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


def _iter_configured_secret_values() -> List[str]:
    secrets_list: List[str] = []
    for i in range(1, MAX_GEMINI_SLOTS + 1):
        val = str(getattr(settings, f"GEMINI_API_KEY_{i}", "") or "").strip()
        if len(val) >= 6:
            secrets_list.append(val)
    grok_val = str(
        getattr(settings, "GROK_API_KEY", "") or os.environ.get("GROK_API_KEY", "") or ""
    ).strip()
    if len(grok_val) >= 6:
        secrets_list.append(grok_val)
    return secrets_list


def sanitize_error_text(raw: str) -> str:
    """Scrub bearer tokens, API keys, and configured secret substrings from strings."""
    cleaned = str(raw or "")
    for secret_val in _iter_configured_secret_values():
        if secret_val in cleaned:
            cleaned = cleaned.replace(secret_val, "[REDACTED]")
    for pattern in _SECRET_SCRUB_PATTERNS:
        if pattern.pattern.startswith("([?&]key=)"):
            cleaned = pattern.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned[:240]


def _parse_retry_after_seconds(response: httpx.Response, max_cap: float) -> Optional[float]:
    raw_header = (response.headers.get("retry-after") or "").strip()
    if not raw_header:
        return None
    try:
        seconds = float(raw_header)
        if seconds > 0:
            return min(seconds, max_cap)
    except ValueError:
        pass
    try:
        retry_dt = parsedate_to_datetime(raw_header)
        if retry_dt.tzinfo is None:
            retry_dt = retry_dt.replace(tzinfo=timezone.utc)
        delta = (retry_dt - datetime.now(timezone.utc)).total_seconds()
        if delta > 0:
            return min(delta, max_cap)
    except Exception:
        pass
    return None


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
    key_fingerprint: str = ""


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
    def __init__(
        self,
        key_slot: str,
        error_type: str,
        safe_message: str,
        retry_after_seconds: Optional[float] = None,
    ):
        super().__init__(safe_message)
        self.key_slot = key_slot
        self.error_type = error_type
        self.safe_message = safe_message
        self.retry_after_seconds = retry_after_seconds


class AIProviderManager:
    """
    Scalable Gemini-only AI orchestrator enforcing deterministic priority order:
      GEMINI_API_KEY_1 -> GEMINI_API_KEY_2 -> ... -> GEMINI_API_KEY_10 (Grok disabled)
    Automatically discovers configured Gemini key slots from environment variables,
    skips empty/revoked/cooldown keys cleanly, honors Retry-After, and scrubs all secrets.
    """

    def __init__(self) -> None:
        self._stats: Dict[str, ProviderSlotStats] = self._build_initial_stats()

    @staticmethod
    def _build_initial_stats() -> Dict[str, ProviderSlotStats]:
        stats: Dict[str, ProviderSlotStats] = {}
        for idx in range(1, MAX_GEMINI_SLOTS + 1):
            slot = gemini_slot_name(idx)
            stats[slot] = ProviderSlotStats(
                key_slot=slot,
                provider="gemini",
                key_env_var=f"GEMINI_API_KEY_{idx}",
                priority=idx,
            )
        return stats

    def reset_stats(self) -> None:
        self._stats = self._build_initial_stats()

    @staticmethod
    def _fingerprint_key(api_key: str) -> str:
        if not api_key:
            return ""
        return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]

    def _sync_slot_key_state(self, stat: ProviderSlotStats, api_key: str) -> None:
        """Reset cooldown/lockout automatically when an API key value changes."""
        fp = self._fingerprint_key(api_key)
        if fp != stat.key_fingerprint:
            stat.key_fingerprint = fp
            stat.cooldown_until_monotonic = 0.0
            if stat.last_error_type == "invalid_credentials":
                stat.last_error_type = None
                stat.last_error_message = None

    def _get_slot_config(self, key_slot: str) -> Tuple[str, str, str, str, str]:
        gemini_base = (
            settings.GEMINI_BASE_URL.strip()
            or "https://generativelanguage.googleapis.com/v1beta"
        )
        gemini_model = settings.GEMINI_MODEL.strip() or "gemini-2.5-flash"
        if gemini_model.startswith("models/"):
            gemini_model = gemini_model[len("models/") :]

        if key_slot == "gemini_primary":
            idx = 1
        elif key_slot == "gemini_secondary":
            idx = 2
        elif key_slot.startswith("gemini_"):
            suffix = key_slot[len("gemini_") :]
            if not suffix.isdigit() or not (3 <= int(suffix) <= MAX_GEMINI_SLOTS):
                raise ValueError(f"Unsupported AI slot: {key_slot}")
            idx = int(suffix)
        else:
            raise ValueError(f"Unsupported AI slot: {key_slot}")

        env_var = f"GEMINI_API_KEY_{idx}"
        api_key = str(getattr(settings, env_var, "") or "").strip()
        return ("gemini", env_var, api_key, gemini_base, gemini_model)

    def get_active_execution_order(self) -> List[str]:
        """Discover all configured Gemini key slots 1..10 in numerical order (skipping empty slots)."""
        order: List[str] = []
        for idx in range(1, MAX_GEMINI_SLOTS + 1):
            slot = gemini_slot_name(idx)
            _, _, api_key, _, _ = self._get_slot_config(slot)
            if api_key:
                order.append(slot)
        return order

    def has_configured_provider(self) -> bool:
        return bool(self.get_active_execution_order())

    def _classify_http_response(
        self, key_slot: str, provider: str, response: httpx.Response
    ) -> Exception:
        status_code = response.status_code
        body_lower = sanitize_error_text(response.text[:600]).lower()
        max_retry_after = float(getattr(settings, "AI_MAX_RETRY_AFTER_SECONDS", 300.0))
        retry_after = _parse_retry_after_seconds(response, max_retry_after)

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
                retry_after_seconds=retry_after,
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
                retry_after_seconds=retry_after,
            )

        if status_code in (408, 409) or status_code >= 500:
            err_type = "timeout" if status_code == 408 else "provider_outage"
            return _ProviderFailoverError(
                key_slot,
                err_type,
                f"Slot '{key_slot}' ({provider}) experienced a temporary server outage (HTTP {status_code}).",
                retry_after_seconds=retry_after,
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
                    retry_after_seconds=retry_after,
                )
            return AINonRetryableRequestError(
                key_slot,
                f"Slot '{key_slot}' ({provider}) rejected malformed application payload (HTTP {status_code}).",
            )

        return _ProviderFailoverError(
            key_slot,
            "upstream_error",
            f"Slot '{key_slot}' ({provider}) returned unexpected status HTTP {status_code}.",
            retry_after_seconds=retry_after,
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

    async def _invoke_slot_once(
        self,
        client: httpx.AsyncClient,
        provider: str,
        key_slot: str,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        prior_history: List[Any],
        user_query: str,
        request_timeout: httpx.Timeout,
        attempt_budget: float,
    ) -> str:
        if provider != "gemini":
            raise ValueError(f"Unsupported AI provider: {provider}")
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
        return await asyncio.wait_for(coro, timeout=attempt_budget)

    async def generate_grounded_reply(
        self,
        system_prompt: str,
        prior_history: List[Any],
        user_query: str,
    ) -> AICompletionResult:
        """
        Execute deterministic Gemini-only failover across GEMINI_API_KEY_1..10
        with bounded timeouts, overall request deadline, cooldowns, and Retry-After handling.
        Grok fallback is disabled. Never logs API keys or prompts.
        """
        per_slot_timeout = max(float(settings.AI_TIMEOUT_SECONDS), 0.05)
        connect_timeout = max(float(getattr(settings, "AI_CONNECT_TIMEOUT_SECONDS", 3.0)), 0.05)
        total_deadline = max(float(getattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 20.0)), 0.05)
        cooldown_seconds = max(float(getattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 30.0)), 0.0)
        invalid_key_cooldown = max(
            float(getattr(settings, "AI_INVALID_KEY_COOLDOWN_SECONDS", 3600.0)), cooldown_seconds
        )
        transient_retries = max(0, min(int(getattr(settings, "AI_TRANSIENT_RETRIES", 0)), 2))
        min_attempt_budget = min(0.15, total_deadline * 0.1)

        overall_deadline_mono = time.monotonic() + total_deadline
        attempts: List[Dict[str, Any]] = []
        any_configured = False
        attempted_count = 0

        async with httpx.AsyncClient(timeout=per_slot_timeout) as client:
            for key_slot in SLOT_ORDER:
                provider, key_env_var, api_key, base_url, model = self._get_slot_config(key_slot)
                stat = self._stats[key_slot]
                self._sync_slot_key_state(stat, api_key)

                if not api_key:
                    continue

                any_configured = True
                now_mono = time.monotonic()

                if stat.cooldown_until_monotonic > now_mono:
                    cooldown_rem = round(stat.cooldown_until_monotonic - now_mono, 2)
                    logger.info(
                        f"Skipping unavailable AI slot during cooldown "
                        f"[slot={key_slot}, provider={provider}, reason={stat.last_error_type}, "
                        f"cooldown_remaining_s={cooldown_rem}]"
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
                    rem_ms = round(max(overall_deadline_mono - now_mono, 0.0) * 1000.0, 2)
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

                max_slot_attempts = 1 + transient_retries
                started = time.monotonic()
                now = datetime.now(timezone.utc)
                stat.last_checked_at = now
                err_type = "upstream_error"
                safe_msg = ""
                retry_after_s: Optional[float] = None

                for sub_attempt in range(max_slot_attempts):
                    sub_remaining = overall_deadline_mono - time.monotonic()
                    if sub_remaining <= min_attempt_budget:
                        break
                    attempt_budget = min(per_slot_timeout, sub_remaining)
                    request_timeout = httpx.Timeout(
                        timeout=attempt_budget,
                        connect=min(connect_timeout, attempt_budget),
                        read=attempt_budget,
                        write=min(connect_timeout, attempt_budget),
                        pool=min(connect_timeout, attempt_budget),
                    )

                    try:
                        content = await self._invoke_slot_once(
                            client=client,
                            provider=provider,
                            key_slot=key_slot,
                            base_url=base_url,
                            api_key=api_key,
                            model=model,
                            system_prompt=system_prompt,
                            prior_history=prior_history,
                            user_query=user_query,
                            request_timeout=request_timeout,
                            attempt_budget=attempt_budget,
                        )

                        latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                        stat.success_count += 1
                        stat.last_latency_ms = latency_ms
                        stat.last_error_type = None
                        stat.last_error_message = None
                        stat.last_success_at = now
                        stat.cooldown_until_monotonic = 0.0
                        fallback_used = attempted_count > 0 or key_slot != "gemini_primary"

                        logger.info(
                            f"AI completion succeeded [slot={key_slot}, provider={provider}, model={model}, "
                            f"latency_ms={latency_ms}, fallback_used={fallback_used}]"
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
                            fallback_used=fallback_used,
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
                        err_type = "timeout"
                        safe_msg = (
                            f"Slot '{key_slot}' ({provider}) timed out after {attempt_budget:.2f}s."
                        )
                    except httpx.RequestError as exc:
                        err_type = "connection_error"
                        safe_msg = f"Slot '{key_slot}' ({provider}) connection failed ({type(exc).__name__})."
                    except _ProviderFailoverError as exc:
                        err_type = exc.error_type
                        safe_msg = sanitize_error_text(exc.safe_message)
                        retry_after_s = exc.retry_after_seconds

                    if (
                        sub_attempt + 1 < max_slot_attempts
                        and err_type in _RETRYABLE_SAME_SLOT_ERRORS
                        and (overall_deadline_mono - time.monotonic()) > min_attempt_budget * 2
                    ):
                        await asyncio.sleep(
                            min(0.15, max((overall_deadline_mono - time.monotonic()) * 0.1, 0.01))
                        )
                        continue
                    break

                attempted_count += 1
                latency_ms = round((time.monotonic() - started) * 1000.0, 2)
                stat.failure_count += 1
                stat.last_latency_ms = latency_ms
                stat.last_error_type = err_type
                stat.last_error_message = safe_msg

                if err_type == "invalid_credentials":
                    stat.cooldown_until_monotonic = time.monotonic() + invalid_key_cooldown
                elif cooldown_seconds > 0 and err_type in _TRANSIENT_COOLDOWN_ERRORS:
                    effective_cooldown = max(cooldown_seconds, retry_after_s or 0.0)
                    stat.cooldown_until_monotonic = time.monotonic() + effective_cooldown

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
                "No Gemini API keys are currently configured.", attempts=attempts
            )

        raise AIAllProvidersFailedError(
            "All configured Gemini API keys are temporarily unavailable. Please try again shortly.",
            attempts=attempts,
        )

    def get_safe_status(self) -> Dict[str, Any]:
        """Return sanitized provider/key-slot telemetry safe for administrators."""
        providers_payload = []
        fallback_chain: List[str] = []
        now_mono = time.monotonic()
        configured_gemini_count = 0

        for key_slot in SLOT_ORDER:
            provider, key_env_var, api_key, _, model = self._get_slot_config(key_slot)
            stat = self._stats[key_slot]
            self._sync_slot_key_state(stat, api_key)
            is_configured = bool(api_key)

            if provider == "gemini" and is_configured:
                configured_gemini_count += 1

            # Always include primary and secondary, plus any configured/active slots 3..10
            include_in_report = (
                key_slot in ("gemini_primary", "gemini_secondary")
                or is_configured
                or stat.success_count > 0
                or stat.failure_count > 0
            )
            if not include_in_report:
                continue

            fallback_chain.append(key_slot)
            cooldown_rem = (
                round(max(stat.cooldown_until_monotonic - now_mono, 0.0), 2)
                if is_configured
                else 0.0
            )

            if not is_configured:
                state = "unconfigured"
            elif stat.last_error_type == "invalid_credentials" and cooldown_rem > 0:
                state = "invalid_key"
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
            "fallback_chain": fallback_chain,
            "configured_gemini_keys_count": configured_gemini_count,
            "max_gemini_slots": MAX_GEMINI_SLOTS,
            "timeout_seconds": settings.AI_TIMEOUT_SECONDS,
            "connect_timeout_seconds": getattr(settings, "AI_CONNECT_TIMEOUT_SECONDS", 3.0),
            "total_deadline_seconds": getattr(settings, "AI_TOTAL_DEADLINE_SECONDS", 20.0),
            "cooldown_seconds": getattr(settings, "AI_SLOT_COOLDOWN_SECONDS", 30.0),
            "providers": providers_payload,
        }


ai_provider_manager = AIProviderManager()
