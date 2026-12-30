import asyncio

import pytest

from mcp_local.auth import (
    BearerAuthMiddleware,
    auth_enabled,
    auth_status_label,
    get_api_token,
    tokens_match,
)

TOKEN = "s3cret-token"


def _make():
    calls = []

    async def inner(scope, receive, send):
        calls.append(scope["type"])
        if scope["type"] == "http":
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

    return BearerAuthMiddleware(inner, TOKEN), calls


def _request(mw, path="/mcp", headers=None, query=b""):
    sent = []

    async def receive():
        return {"type": "http.request"}

    async def send(msg):
        sent.append(msg)

    scope = {
        "type": "http",
        "path": path,
        "headers": headers or [],
        "query_string": query,
    }
    asyncio.run(mw(scope, receive, send))
    return sent[0]["status"]


def test_no_credentials_is_401():
    mw, calls = _make()
    assert _request(mw) == 401
    assert calls == []


def test_wrong_bearer_is_401():
    mw, calls = _make()
    assert _request(mw, headers=[(b"authorization", b"Bearer nope")]) == 401
    assert calls == []


def test_wrong_scheme_is_401():
    mw, _ = _make()
    assert _request(mw, headers=[(b"authorization", f"Basic {TOKEN}".encode())]) == 401


def test_correct_bearer_passes():
    mw, calls = _make()
    assert _request(mw, headers=[(b"authorization", f"Bearer {TOKEN}".encode())]) == 200
    assert calls == ["http"]


def test_bearer_scheme_is_case_insensitive():
    mw, _ = _make()
    assert _request(mw, headers=[(b"authorization", f"bearer {TOKEN}".encode())]) == 200


def test_query_token_is_not_accepted():
    mw, calls = _make()
    assert _request(mw, query=f"token={TOKEN}".encode()) == 401
    assert calls == []


def test_lifespan_passes_through():
    mw, calls = _make()

    async def noop(*_):
        return None

    asyncio.run(mw({"type": "lifespan"}, noop, noop))
    assert calls == ["lifespan"]


def test_empty_token_rejected_at_construction():
    with pytest.raises(ValueError):
        BearerAuthMiddleware(lambda *a: None, "")


def test_tokens_match_is_length_safe():
    assert tokens_match("short", "a-much-longer-token") is False
    assert tokens_match(TOKEN, TOKEN) is True


def test_auth_disabled_when_token_unset(monkeypatch):
    monkeypatch.delenv("AGENT_API_TOKEN", raising=False)
    assert get_api_token() == ""
    assert auth_enabled() is False
    assert auth_status_label() == "DISABLED"


def test_auth_disabled_when_token_blank(monkeypatch):
    monkeypatch.setenv("AGENT_API_TOKEN", "   ")
    assert get_api_token() == ""
    assert auth_enabled() is False
    assert auth_status_label() == "DISABLED"


def test_auth_enabled_when_token_set(monkeypatch):
    monkeypatch.setenv("AGENT_API_TOKEN", TOKEN)
    assert get_api_token() == TOKEN
    assert auth_enabled() is True
    assert auth_status_label() == "ENABLED"
