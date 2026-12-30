"""Redact configured secrets from strings before they are logged."""
from __future__ import annotations

import os
from typing import Any

SECRET_ENV_VARS = (
    "AGENT_API_TOKEN",
    "GEMINI_API_KEY",
)

_REDACTED = "[REDACTED]"


def secret_values() -> list[str]:
    """Return non-empty secret values currently present in the environment."""
    values: list[str] = []
    seen: set[str] = set()
    for name in SECRET_ENV_VARS:
        value = os.getenv(name, "")
        if value and value not in seen:
            seen.add(value)
            values.append(value)
    # Longest first so overlapping secrets redact completely.
    values.sort(key=len, reverse=True)
    return values


def redact_text(value: str) -> str:
    """Replace any configured secret values found in *value*."""
    if not value:
        return value
    redacted = value
    for secret in secret_values():
        if secret in redacted:
            redacted = redacted.replace(secret, _REDACTED)
    return redacted


def redact_data(value: Any) -> Any:
    """Recursively redact secrets from strings nested in dicts/lists/tuples."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {k: redact_data(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_data(v) for v in value]
    if isinstance(value, tuple):
        return tuple(redact_data(v) for v in value)
    return value
