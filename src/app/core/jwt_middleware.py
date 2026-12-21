from collections.abc import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse

from .security import decode_access_token


class JWTMiddleware:

    public_paths = frozenset({
        "/auth/login",
        "/auth/signup",
        "/docs",
        "/docs/oauth2-redirect",
        "/openapi.json",
        "/redoc",
    })

    def __init__(self, app: Callable[..., Awaitable[None]]) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        if request.method == "OPTIONS" or request.url.path in self.public_paths:
            await self.app(scope, receive, send)
            return

        authorization = request.headers.get("Authorization")
        if not authorization:
            await self._send_unauthorized(scope, receive, send, "Missing bearer token")
            return

        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            await self._send_unauthorized(
                scope, receive, send, "Invalid authorization header"
            )
            return

        payload = decode_access_token(token.strip())
        if payload is None:
            await self._send_unauthorized(
                scope, receive, send, "Invalid or expired token"
            )
            return

        # Reuse the scope so FastAPI receives the decoded claims through
        # request.state without any role or database checks.
        scope.setdefault("state", {})["jwt_payload"] = payload
        await self.app(scope, receive, send)

    @staticmethod
    async def _send_unauthorized(scope, receive, send, detail: str) -> None:
        response = JSONResponse(
            status_code=401,
            content={"detail": detail},
            headers={"WWW-Authenticate": "Bearer"},
        )
        await response(scope, receive, send)
