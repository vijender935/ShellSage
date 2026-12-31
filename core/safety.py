from __future__ import annotations

from config.settings import RISKY_COMMAND_PATTERNS

def is_risky_command(command: str) -> bool:
    cmd = (command or "").strip().lower()
    if not cmd:
        return False
    return any(pat in cmd for pat in RISKY_COMMAND_PATTERNS)
