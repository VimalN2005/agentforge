"""Secret redaction and payload size guard helpers for safe trace capture."""

from __future__ import annotations

import json
import re
from typing import Any

REDACTED = "[REDACTED]"

SENSITIVE_KEYS: frozenset[str] = frozenset(
    {
        "api_key",
        "apikey",
        "authorization",
        "auth_token",
        "access_token",
        "refresh_token",
        "password",
        "passwd",
        "secret",
        "client_secret",
        "private_key",
        "x-api-key",
        "cookie",
        "set-cookie",
    }
)

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


def _is_sensitive_key(key: str) -> bool:
    normalized = key.strip().lower().replace(" ", "_")
    if normalized in SENSITIVE_KEYS:
        return True
    return any(marker in normalized for marker in ("api_key", "apikey", "secret", "password", "private_key"))


def _redact_string(value: str) -> str:
    redacted = value
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(REDACTED, redacted)
    return redacted


def redact_data(value: Any) -> Any:
    """Recursively redact sensitive keys and common credential patterns."""
    if isinstance(value, dict):
        result: dict[Any, Any] = {}
        for k, v in value.items():
            if isinstance(k, str) and _is_sensitive_key(k):
                result[k] = REDACTED
            else:
                result[k] = redact_data(v)
        return result
    if isinstance(value, list):
        return [redact_data(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_data(item) for item in value)
    if isinstance(value, str):
        return _redact_string(value)
    return value


def enforce_payload_limit(value: Any, max_bytes: int) -> Any:
    """Return ``value`` if its serialized JSON fits within ``max_bytes``.

    When oversized, returns an explicit truncation envelope so data loss is
    never silent and storage cannot be flooded by huge traces.
    """
    if value is None:
        return None
    try:
        serialized = json.dumps(value, default=str, ensure_ascii=False)
    except (TypeError, ValueError):
        serialized = str(value)

    raw_bytes = serialized.encode("utf-8", errors="replace")
    if len(raw_bytes) <= max_bytes:
        return value

    preview_limit = max(64, max_bytes // 4)
    preview = serialized[:preview_limit]
    return {
        "_truncated": True,
        "original_bytes": len(raw_bytes),
        "max_bytes": max_bytes,
        "preview": preview,
    }
