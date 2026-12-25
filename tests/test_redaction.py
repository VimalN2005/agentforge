"""Unit tests for secret redaction and payload size guards."""

from agentforge.capture.redaction import REDACTED, enforce_payload_limit, redact_data


def test_redacts_sensitive_dict_keys_recursively() -> None:
    raw = {
        "user": "vimal",
        "api_key": "super-secret",
        "nested": {
            "Authorization": "Bearer abc.def.ghi",
            "db_password": "pw123",
            "safe": "hello",
        },
        "items": [{"client_secret": "xyz"}, "ok"],
    }

    cleaned = redact_data(raw)

    assert cleaned["user"] == "vimal"
    assert cleaned["api_key"] == REDACTED
    assert cleaned["nested"]["Authorization"] == REDACTED
    assert cleaned["nested"]["db_password"] == REDACTED
    assert cleaned["nested"]["safe"] == "hello"
    assert cleaned["items"][0]["client_secret"] == REDACTED
    assert cleaned["items"][1] == "ok"


def test_redacts_inline_credential_patterns_in_strings() -> None:
    text = "Using key sk-1234567890abcdef and header Bearer mytoken123"
    cleaned = redact_data(text)

    assert "sk-1234567890abcdef" not in cleaned
    assert "mytoken123" not in cleaned
    assert cleaned.count(REDACTED) == 2


def test_enforce_payload_limit_passes_small_and_truncates_large() -> None:
    small = {"msg": "ok"}
    assert enforce_payload_limit(small, max_bytes=1024) == small

    large = {"blob": "x" * 2048}
    result = enforce_payload_limit(large, max_bytes=1024)
    assert isinstance(result, dict)
    assert result["_truncated"] is True
    assert result["original_bytes"] > 1024
    assert result["max_bytes"] == 1024
    assert isinstance(result["preview"], str)
