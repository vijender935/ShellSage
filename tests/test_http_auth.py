from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from mcp_local.auth import BearerAuthMiddleware

TOKEN = "http-secret-token"


async def _ok(_request):
    return PlainTextResponse("ok")


def _inner_app():
    return Starlette(routes=[Route("/mcp", _ok, methods=["GET", "POST"])])


def test_http_auth_disabled_allows_unauthenticated_requests():
    client = TestClient(_inner_app())
    response = client.get("/mcp")
    assert response.status_code == 200
    assert response.text == "ok"


def test_http_missing_token_is_401():
    client = TestClient(BearerAuthMiddleware(_inner_app(), TOKEN))
    response = client.get("/mcp")
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"
    assert "unauthorized" in response.text


def test_http_invalid_token_is_401():
    client = TestClient(BearerAuthMiddleware(_inner_app(), TOKEN))
    response = client.get("/mcp", headers={"Authorization": "Bearer wrong-token"})
    assert response.status_code == 401


def test_http_valid_token_passes():
    client = TestClient(BearerAuthMiddleware(_inner_app(), TOKEN))
    response = client.get("/mcp", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200
    assert response.text == "ok"
