"""Core enumerations for AgentForge trace models and policies."""

from enum import Enum


class RunStatus(str, Enum):
    """Lifecycle status of an agent execution run."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class EventType(str, Enum):
    """Canonical event types recorded within an agent run."""

    RUN_STARTED = "RUN_STARTED"
    LLM_REQUEST = "LLM_REQUEST"
    LLM_RESPONSE = "LLM_RESPONSE"
    TOOL_STARTED = "TOOL_STARTED"
    TOOL_COMPLETED = "TOOL_COMPLETED"
    TOOL_FAILED = "TOOL_FAILED"
    RETRY = "RETRY"
    EXCEPTION = "EXCEPTION"
    RUN_COMPLETED = "RUN_COMPLETED"
    RUN_FAILED = "RUN_FAILED"


class RecordingErrorPolicy(str, Enum):
    """Behavior when the recorder or storage backend fails during a live run."""

    FAIL_OPEN = "fail_open"
    FAIL_CLOSED = "fail_closed"


class ReplayMode(str, Enum):
    """Supported replay modes for v0.1.

    Note: ``what_if`` counterfactual replay is intentionally deferred to v0.2.
    """

    PLAYBACK = "playback"
    RE_EXECUTE = "re_execute"
