from __future__ import annotations

import hashlib
import hmac
import os

_UNAUTHORIZED_BODY = b'{"error":"unauthorized"}'

def get_api_token() -> str:
    return os.getenv("AGENT_API_TOKEN", "").strip()

def auth_enabled() -> bool:
    return bool(get_api_token())

def auth_status_label() -> str:
    return "ENABLED" if auth_enabled() else "DISABLED"

def tokens_match(presented: str, expected: str) -> bool:
    presented_digest = hashlib.sha256((presented or "").encode("utf-8")).digest()
    expected_digest = hashlib.sha256((expected or "").encode("utf-8")).digest()
    return hmac.compare_digest(presented_digest, expected_digest)

class BearerAuthMiddleware:

    def __init__(self, app, token: str, exempt_paths: tuple[str, ...] = ()):
        token = (token or "").strip()
        if not token:
            raise ValueError("BearerAuthMiddleware requires a non-empty token")
        self.app = app
        self._token = token
        self._exempt = frozenset(exempt_paths)

    def _presented_token(self, scope) -> str:
        for key, value in scope.get("headers", []):
            if key == b"authorization":
                scheme, _, cred = value.partition(b" ")
                if scheme.lower() == b"bearer":
                    return cred.strip().decode("latin-1")
                return ""
        return ""

    def _authorized(self, scope) -> bool:
        return tokens_match(self._presented_token(scope), self._token)

    async def __call__(self, scope, receive, send):
        kind = scope["type"]

        if kind == "lifespan":
            await self.app(scope, receive, send)
            return

        if kind == "http":
            if scope.get("path") in self._exempt or self._authorized(scope):
                await self.app(scope, receive, send)
                return
            await send({
                "type": "http.response.start",
                "status": 401,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"www-authenticate", b"Bearer"),
                ],
            })
            await send({"type": "http.response.body", "body": _UNAUTHORIZED_BODY})
            return

        if kind == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return

        await self.app(scope, receive, send)
