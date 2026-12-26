"""Optional API key authentication helper for the AgentForge server."""

from __future__ import annotations

import secrets
from collections.abc import Callable

from fastapi import Header, HTTPException, status


def build_api_key_dependency(expected_key: str | None) -> Callable[..., None]:
    """Return a FastAPI dependency enforcing ``X-API-Key`` when configured.

    In local-first mode (``expected_key is None``), requests are allowed
    without authentication. When set, keys are compared in constant time.
    """

    def _verify(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
        if expected_key is None:
            return
        if x_api_key is None or not secrets.compare_digest(x_api_key, expected_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing X-API-Key header",
            )

    return _verify
