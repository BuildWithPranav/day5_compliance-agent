"""
ComplianceIQ — Main FastAPI Application
=========================================
Enterprise-grade AI Compliance & Regulatory Monitoring Agent.

Run:
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.database import engine, Base
from backend.api.router import api_router
from backend.utils.logging import logger
from backend.services.scheduler.jobs import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    # ── Startup ──
    logger.info(f"🚀 {settings.APP_NAME} v1.0 starting up...")
    logger.info(f"   Environment: {settings.APP_ENV}")

    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("   Database tables created/verified")

    # Start scheduler
    if not settings.is_development or settings.APP_ENV == "production":
        start_scheduler()
        logger.info("   Scheduler started")
    else:
        logger.info("   Scheduler disabled in development mode")

    logger.info(f"✅ {settings.APP_NAME} is ready!")
    yield

    # ── Shutdown ──
    logger.info(f"🛑 {settings.APP_NAME} shutting down...")
    stop_scheduler()
    await engine.dispose()
    logger.info("   Goodbye!")


# ── Create FastAPI app ──
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "AI-powered compliance monitoring platform that continuously monitors "
        "Indian regulatory changes (SEBI, RBI, MCA, GST, IRDAI), analyzes impact, "
        "generates action items, and proactively alerts stakeholders."
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


# ── Middleware ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request Logging Middleware ──
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log every API request with timing."""
    start_time = datetime.now(timezone.utc)

    response: Response = await call_next(request)

    duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

    logger.info(
        f"  {request.method} {request.url.path} → "
        f"{response.status_code} ({duration_ms:.0f}ms)"
    )

    return response


# ── Global Exception Handler ──
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch unhandled exceptions and return structured error responses."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error": str(exc) if settings.APP_DEBUG else "An unexpected error occurred",
        },
    )


# ── Include API Routes ──
app.include_router(api_router)


# ── Health Check ──
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "environment": settings.APP_ENV,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "description": "AI-Powered Compliance & Regulatory Monitoring Agent",
        "docs": f"{settings.APP_URL}/api/docs",
        "health": f"{settings.APP_URL}/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.APP_DEBUG,
    )
