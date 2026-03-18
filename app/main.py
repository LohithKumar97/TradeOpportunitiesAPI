from __future__ import annotations

from fastapi import FastAPI

from app.api.router import router
from app.core.logging import configure_logging
from app.core.middleware import SessionAndRateLimitMiddleware
from app.core.rate_limit import InMemoryRateLimiter
from app.settings import settings


def create_app() -> FastAPI:
    configure_logging()

    app = FastAPI(
        title="Trade Opportunities API",
        version="0.1.0",
        description="FastAPI service that returns markdown trade opportunity analysis for India sectors.",
    )

    limiter = InMemoryRateLimiter(
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
    app.add_middleware(SessionAndRateLimitMiddleware, limiter=limiter)

    app.include_router(router)
    return app


app = create_app()

