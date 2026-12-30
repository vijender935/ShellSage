from mcp_local.server import agent_status, build_agent_status


def test_agent_status_reports_disabled_without_token(monkeypatch):
    monkeypatch.delenv("AGENT_API_TOKEN", raising=False)
    status = build_agent_status()
    assert "Auth: DISABLED" in status
    assert "AGENT_API_TOKEN" not in status


def test_agent_status_reports_enabled_without_leaking_token(monkeypatch):
    monkeypatch.setenv("AGENT_API_TOKEN", "super-secret-token-value")
    status = agent_status()
    assert "Auth: ENABLED" in status
    assert "super-secret-token-value" not in status
    assert "Auth: DISABLED" not in status
