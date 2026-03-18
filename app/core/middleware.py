from __future__ import annotations

from typing import Callable

from fastapi import Request, Response
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.rate_limit import InMemoryRateLimiter
from app.core.sessions import session_store
from app.settings import settings


class SessionAndRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limiter: InMemoryRateLimiter) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.limiter = limiter

    async def dispatch(self, request: Request, call_next: Callable) -> Response:  # type: ignore[override]
        signed = request.cookies.get("session_id")
        sid = session_store.unsign(signed) if signed else None
        if sid is None:
            sid = session_store.new_session_id()
            signed = session_store.sign(sid)

        session_store.touch(sid)
        request.state.session_id = sid

        # Try to extract user from Authorization header early so rate limiting works
        # even when clients don't persist cookies (e.g., curl without -c/-b).
        user_sub = _try_get_user_sub_from_bearer(request)
        if user_sub:
            request.state.user_sub = user_sub
        key = f"user:{user_sub}" if isinstance(user_sub, str) and user_sub else f"session:{sid}"

        allowed, remaining, reset = self.limiter.check_and_increment(key)
        if not allowed:
            resp = Response(
                content="Rate limit exceeded",
                status_code=429,
                media_type="text/plain",
            )
            resp.headers["Retry-After"] = str(reset)
            resp.headers["X-RateLimit-Limit"] = str(settings.rate_limit_requests)
            resp.headers["X-RateLimit-Remaining"] = "0"
            resp.headers["X-RateLimit-Reset"] = str(reset)
            resp.set_cookie(
                "session_id",
                signed,
                httponly=True,
                secure=False,  # set True behind HTTPS
                samesite="lax",
                max_age=60 * 60 * 24 * 7,
            )
            return resp

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(settings.rate_limit_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset)
        response.set_cookie(
            "session_id",
            signed,
            httponly=True,
            secure=False,  # set True behind HTTPS
            samesite="lax",
            max_age=60 * 60 * 24 * 7,
        )
        return response


def _try_get_user_sub_from_bearer(request: Request) -> str | None:
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth:
        return None
    if not auth.lower().startswith("bearer "):
        return None
    token = auth.split(" ", 1)[1].strip()
    if not token:
        return None
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
        )
    except JWTError:
        return None
    sub = payload.get("sub")
    return sub if isinstance(sub, str) and sub else None

