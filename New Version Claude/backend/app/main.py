"""FastAPI entry point (complete: all routers + security + rate limiting)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1 import (admin, auth, backup, cleaning, collaboration, connectors,
                        dashboards, eda, forecasting, governance, i18n, jobs,
                        logic, ml, monitoring, nl_query, projects,
                        report_builder, reports, semantic, copilot, research, command)
from app.core.config import settings
from app.db.session import init_db

limiter = Limiter(key_func=get_remote_address, storage_uri=settings.redis_url)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.APP_NAME, version="2.0.0", debug=settings.DEBUG, lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware, allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        resp.headers["Content-Security-Policy"] = "default-src 'self'"
        return resp


app.add_middleware(SecurityHeadersMiddleware)

ROUTERS = (
    # core
    auth.router, cleaning.router, forecasting.router, semantic.router,
    dashboards.router, connectors.router, projects.router, logic.router,
    reports.router, i18n.router, jobs.router,
    # priority modules
    nl_query.router, eda.router, collaboration.router,
    report_builder.router, governance.router,
    # enterprise / infra modules
    ml.router, monitoring.router, backup.router, admin.router, copilot.router,
    command.router,
)
for r in ROUTERS:
    app.include_router(r, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.ENV}