"""
GeoVision AI Backend — FastAPI application (Phase 0 foundation per DEVELOPMENT_LOOP.md)
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import logging
import sys

from backend.app.core.config import settings
from backend.app.core.security import get_current_user  # used in routers

# Routers
from backend.app.api.v1.projects import router as projects_router
from backend.app.api.v1.predict import router as predict_router
from backend.app.api.v1.weather import router as weather_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("geovision")

limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup validation
    if settings.environment == "production":
        if settings.secret_key in ("dev-only-change-in-prod", ""):
            logger.critical("SECRET_KEY is not set or is the default value. Refusing to start in production.")
            sys.exit(1)
        if "*" in settings.backend_cors_origins:
            logger.critical("CORS origins contains wildcard '*' in production. Refusing to start.")
            sys.exit(1)

    logger.info("🚀 Starting GeoVision AI backend")
    yield
    logger.info("🛑 Shutting down GeoVision AI backend")

app = FastAPI(
    title=settings.app_name,
    description="AI geospatial mineral prospectivity for Southern Africa. See docs/DEVELOPMENT_LOOP.md",
    version="0.1.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — deny by default; explicit origins required
allow_creds = len(settings.backend_cors_origins) > 0 and "*" not in settings.backend_cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=allow_creds,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.get("/health", tags=["system"])
@limiter.exempt
async def health(request: Request):
    """Liveness / readiness probe."""
    return {
        "status": "healthy",
        "app": settings.app_name,
    }

@app.get("/", tags=["system"])
@limiter.exempt
async def root(request: Request):
    return {
        "message": "Welcome to GeoVision AI. See /docs",
        "docs": "/docs",
        "health": "/health"
    }

# Include routers
app.include_router(projects_router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(predict_router, prefix="/api/v1", tags=["predict"])
app.include_router(weather_router, prefix="/api/v1", tags=["weather", "real-time"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
