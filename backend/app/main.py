"""Financial Analysis Platform – FastAPI entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.data.cache import cache
from app.db.database import close_db, init_db

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Logging ─────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)


# ── Lifespan ────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Startup / shutdown lifecycle for the application."""
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)

    # Startup
    await init_db()
    await cache.connect()

    logger.info("Application startup complete")
    yield

    # Shutdown
    await cache.close()
    await close_db()
    logger.info("Application shutdown complete")


# ── App ─────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health check ────────────────────────────────────────────────────
@app.get("/health", tags=["meta"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}


# ── Router registration ────────────────────────────────────────────
# Routers are imported lazily so the module can be loaded even when
# downstream code (agents, graph) hasn't been created yet.
def _register_routers() -> None:
    try:
        from app.api.v1 import analysis, market_data, graph, agents, ws  # noqa: F401

        app.include_router(analysis.router, prefix="/api/v1", tags=["analysis"])
        app.include_router(market_data.router, prefix="/api/v1", tags=["market"])
        app.include_router(graph.router, prefix="/api/v1", tags=["graph"])
        app.include_router(agents.router, prefix="/api/v1", tags=["agents"])
        app.include_router(ws.router, prefix="/api/v1", tags=["websocket"])
        logger.info("API v1 routers registered")
    except ImportError as e:
        logger.warning("API v1 routers not yet available – skipping registration: %s", e)


_register_routers()
