# ============================================================
# app/main.py
# FastAPI application factory.
# Registers middleware, CORS, routers, startup/shutdown hooks.
# ============================================================

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.routes.contact import router as contact_router
from app.api.routes.misc import (
    analytics_router,
    github_router,
    router as health_router,
    skills_router,
)
from app.api.routes.projects import router as projects_router
from app.core.config import settings
from app.db.database import create_tables

# ── Logging configuration ─────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Rate limiter setup ────────────────────────────────────────
# Uses the client IP as the key; falls back gracefully if behind proxy.
limiter = Limiter(key_func=get_remote_address, default_limits=["200/hour"])


# ── Lifespan context (startup + shutdown) ─────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once at startup and once at shutdown.
    On startup: creates DB tables if they don't exist.
    """
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"   DEBUG={settings.DEBUG}")
    logger.info(f"   DATABASE_URL={settings.DATABASE_URL}")
    logger.info(f"   ALLOWED_ORIGINS={settings.allowed_origins_list}")

    # Create all DB tables (safe to run even if tables already exist)
    await create_tables()
    logger.info("✅ Database tables ready")

    yield  # ← Application runs here

    logger.info("👋 Shutting down...")


# ── Create FastAPI app instance ───────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Portfolio backend API — handles contact form submissions, "
        "project CRUD, GitHub integration, and analytics."
    ),
    docs_url="/docs",          # Swagger UI at /docs
    redoc_url="/redoc",        # ReDoc UI at /redoc
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


# ════════════════════════════════════════════════════════════
# MIDDLEWARE
# ════════════════════════════════════════════════════════════

# ── 1. CORS — allows the Next.js frontend to call this API ───
# This is the most important middleware for frontend–backend connection.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,  # e.g. ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ── 2. Rate Limiting middleware ───────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# ── 3. Request logging middleware ────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Logs every incoming request and its response status."""
    logger.debug(f"→ {request.method} {request.url.path}")
    response = await call_next(request)
    logger.debug(f"← {request.method} {request.url.path} [{response.status_code}]")
    return response


# ── 4. Global exception handler ──────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catches any unhandled exception and returns a clean JSON error.
    Prevents stack traces leaking to clients in production.
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error"},
    )


# ════════════════════════════════════════════════════════════
# ROUTES
# ════════════════════════════════════════════════════════════

# All routes are prefixed with /api for clean separation
API_PREFIX = "/api"

app.include_router(health_router,    prefix=API_PREFIX)
app.include_router(contact_router,   prefix=API_PREFIX)
app.include_router(projects_router,  prefix=API_PREFIX)
app.include_router(skills_router,    prefix=API_PREFIX)
app.include_router(analytics_router, prefix=API_PREFIX)
app.include_router(github_router,    prefix=API_PREFIX)


# ── Root redirect → Swagger docs ─────────────────────────────
@app.get("/", include_in_schema=False)
async def root():
    return {"message": f"Welcome to {settings.APP_NAME}", "docs": "/docs"}
