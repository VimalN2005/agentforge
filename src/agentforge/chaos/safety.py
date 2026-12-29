"""Safety guards preventing chaos fault injection in production environments."""

from __future__ import annotations

from agentforge.chaos.errors import UnsafeChaosEnvironmentError

BLOCKED_ENVIRONMENTS: frozenset[str] = frozenset({"prod", "production", "live"})


def ensure_safe_chaos_environment(
    environment: str,
    allowed_environments: tuple[str, ...] = ("test", "local", "ci"),
) -> None:
    """Raise ``UnsafeChaosEnvironmentError`` when ``environment`` is unsafe."""
    normalized = environment.strip().lower()
    if normalized in BLOCKED_ENVIRONMENTS:
        raise UnsafeChaosEnvironmentError(
            f"Chaos fault injection is forbidden in production environment {environment!r}"
        )
    allowed = {env.strip().lower() for env in allowed_environments}
    if normalized not in allowed:
        raise UnsafeChaosEnvironmentError(
            f"Environment {environment!r} is not in allowed chaos environments: {sorted(allowed)}"
        )
