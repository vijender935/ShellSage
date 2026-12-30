import json
from pathlib import Path

from security.audit import log_tool_call
from security.redact import redact_text


def test_redact_text_strips_configured_secrets(monkeypatch):
    monkeypatch.setenv("AGENT_API_TOKEN", "token-value-123")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key-xyz")
    text = "token=token-value-123 key=gemini-key-xyz"
    redacted = redact_text(text)
    assert "token-value-123" not in redacted
    assert "gemini-key-xyz" not in redacted
    assert "[REDACTED]" in redacted


def test_audit_log_never_writes_secrets(ws, tmp_path, monkeypatch):
    token = "audit-token-secret"
    gemini = "audit-gemini-secret"
    monkeypatch.setenv("AGENT_API_TOKEN", token)
    monkeypatch.setenv("GEMINI_API_KEY", gemini)

    import config.settings as settings
    import security.audit as audit

    log_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(settings, "AUDIT_LOG_PATH", str(log_path))
    monkeypatch.setattr(audit, "AUDIT_LOG_PATH", str(log_path))
    monkeypatch.setattr(audit, "WORKSPACE", ws)

    log_tool_call(
        "run_command",
        {"command": f"echo {token} {gemini}", "timeout": 30},
        {"success": False, "error": f"failed with {gemini}"},
        source="mcp",
        duration_ms=1.0,
    )

    contents = Path(log_path).read_text(encoding="utf-8")
    assert token not in contents
    assert gemini not in contents
    entry = json.loads(contents.splitlines()[0])
    assert "[REDACTED]" in entry["args"]["command"]
    assert "[REDACTED]" in entry["error"]
