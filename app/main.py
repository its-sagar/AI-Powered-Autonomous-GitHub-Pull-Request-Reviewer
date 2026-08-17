"""
app/main.py — FastAPI application factory.
Registers all routers, middleware, lifespan events, and rate limiting.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.utils.logging import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown."""
    logger.info("Starting AI PR Reviewer", env=settings.app_env)

    # Startup: verify DB connection
    from app.database.engine import engine
    from sqlalchemy import text
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    logger.info("Database connection verified")

    yield

    # Shutdown
    await engine.dispose()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="AI-Powered GitHub PR Reviewer",
        description=(
            "Production-grade AI system for automated GitHub PR reviews "
            "with Human-in-the-Loop approval workflow."
        ),
        version="1.0.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )

    # ── Middleware ──────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else ["https://your-domain.com"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # ── Routers ─────────────────────────────────────────────
    from app.api.webhook import router as webhook_router
    from app.api.review import router as review_router
    from app.api.approval import router as approval_router
    from app.api.fix import router as fix_router
    from app.api.status import router as status_router
    from app.api.sync import router as sync_router
    from app.api.analytics import router as analytics_router
    from app.api.auth import router as auth_router
    from app.api.ws import router as ws_router

    app.include_router(webhook_router)
    app.include_router(review_router)
    app.include_router(approval_router)
    app.include_router(fix_router)
    app.include_router(status_router)
    app.include_router(sync_router)
    app.include_router(analytics_router)
    app.include_router(auth_router)
    app.include_router(ws_router)

    # ── Static files (dashboard) ────────────────────────────
    import os
    if os.path.exists("frontend"):
        app.mount("/dashboard", StaticFiles(directory="frontend", html=True), name="dashboard")

    # ── Health check ────────────────────────────────────────
    @app.get("/health", tags=["Health"])
    async def health() -> dict:
        return {"status": "healthy", "version": "1.0.0", "env": settings.app_env}

    return app


app = create_app()
