"""Controlled fault types and exception hierarchy for isolated chaos testing."""

from __future__ import annotations

from enum import Enum


class FaultType(str, Enum):
    """Supported synthetic fault classes for chaos scenarios."""

    TIMEOUT = "timeout"
    HTTP_429 = "http_429"
    HTTP_500 = "http_500"
    CONNECTION_ERROR = "connection_error"
    MALFORMED_OUTPUT = "malformed_output"
    INTERMITTENT = "intermittent"


class ChaosError(RuntimeError):
    """Base error raised by AgentForge controlled fault injection."""


class UnsafeChaosEnvironmentError(ChaosError):
    """Raised when chaos injection is attempted outside an allowed test env."""


class InjectedFaultError(ChaosError):
    """Raised to simulate a transient or terminal downstream failure."""

    def __init__(self, fault_type: FaultType, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.fault_type = fault_type
        self.status_code = status_code
