"""
FastAPI application entry point.

Assembles all routers, middleware, startup/shutdown hooks,
static file serving, and the health check endpoint.
"""

import time
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from loguru import logger

from app.config import settings
from app.database import init_db
from app.routers import (
    auth_router,
    speech_router,
    text_to_sign_router,
    sign_to_text_router,
    tts_router,
    language_router,
    live_router,
    history_router,
)
from app.services.collaboration_service import collaboration_service
from app.models.schemas import HealthResponse


# ── Track uptime ─────────────────────────────────────────────
_start_time: float = 0.0


# ── Lifespan (startup + shutdown) ────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Runs startup logic before yield, shutdown logic after.
    """
    global _start_time
    _start_time = time.time()

    # ── STARTUP ──────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info(f"  {settings.APP_NAME} v{settings.VERSION}")
    logger.info("=" * 60)

    # Initialize database tables
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized ✓")

    # Start WebSocket cleanup background task
    cleanup_task = asyncio.create_task(
        collaboration_service.start_cleanup_loop()
    )
    logger.info("WebSocket cleanup loop started ✓")

    # Pre-load ML models in background (non-blocking)
    async def _preload_models():
        try:
            from app.ml.sign_language_model import model_manager
            logger.info("Pre-loading ML models...")
            model_manager.get_cnn("ASL")
            model_manager.get_lstm("ASL")
            logger.info("ML models pre-loaded ✓")
        except Exception as e:
            logger.warning(f"ML model pre-load failed (non-fatal): {e}")

    asyncio.create_task(_preload_models())

    logger.info(f"Server ready — docs at http://localhost:8000/docs")
    logger.info("=" * 60)

    yield  # ← Application runs here

    # ── SHUTDOWN ─────────────────────────────────────────────
    logger.info("Shutting down...")
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass
    logger.info("Shutdown complete")


# ── Create FastAPI app ───────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description=(
        "AI-powered real-time communication system that converts between "
        "speech, text, and sign language (ASL & KSL). Features include "
        "speech recognition, text-to-sign animation, sign language video "
        "recognition, text-to-speech, and real-time WebSocket collaboration."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    responses={
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {"detail": "An unexpected error occurred"}
                }
            },
        }
    },
)


# ── CORS Middleware ──────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request timing middleware ────────────────────────────────
@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    """Add X-Process-Time header to every response."""
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed:.2f}"
    return response


# ── Global exception handler ────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch unhandled exceptions and return a clean JSON error."""
    logger.error(f"Unhandled exception on {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An internal server error occurred",
            "error_type": type(exc).__name__,
        },
    )


# ── Static files (uploaded audio/video, animations) ─────────
app.mount(
    "/uploads",
    StaticFiles(directory=settings.UPLOAD_DIR),
    name="uploads",
)
app.mount(
    "/static",
    StaticFiles(directory=settings.STATIC_DIR),
    name="static",
)


# ── Register Routers ────────────────────────────────────────
app.include_router(auth_router)
app.include_router(speech_router)
app.include_router(text_to_sign_router)
app.include_router(sign_to_text_router)
app.include_router(tts_router)
app.include_router(language_router)
app.include_router(live_router)
app.include_router(history_router)


# ── Health Check ─────────────────────────────────────────────
@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check",
)
async def health_check():
    """
    System health check endpoint.
    Returns server status, uptime, and loaded model information.
    """
    from app.ml.sign_language_model import model_manager

    uptime = time.time() - _start_time if _start_time else 0

    return HealthResponse(
        status="healthy",
        version=settings.VERSION,
        uptime_seconds=round(uptime, 2),
        database="connected",
        models_loaded=model_manager.models_status(),
    )


# ── Root endpoint ────────────────────────────────────────────
@app.get(
    "/",
    tags=["System"],
    summary="API information",
)
async def root():
    """API root — returns service information and available endpoints."""
    return {
        "service": settings.APP_NAME,
        "version": settings.VERSION,
        "documentation": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "endpoints": {
            "auth": {
                "register": "POST /api/auth/register",
                "login": "POST /api/auth/login",
                "logout": "POST /api/auth/logout",
                "profile": "GET /api/auth/me",
            },
            "speech_to_text": {
                "convert": "POST /api/speech-to-text",
                "engines": "GET /api/speech-to-text/engines",
            },
            "text_to_sign": {
                "convert": "POST /api/text-to-sign",
                "supported_words": "GET /api/text-to-sign/supported-words",
            },
            "sign_to_text": {
                "convert": "POST /api/sign-to-text",
            },
            "text_to_speech": {
                "convert": "POST /api/text-to-speech",
                "engines": "GET /api/text-to-speech/engines",
            },
            "language": {
                "set": "POST /api/language",
                "get": "GET /api/language",
                "supported": "GET /api/language/supported",
            },
            "live": {
                "create_room": "POST /api/live/rooms",
                "list_rooms": "GET /api/live/rooms",
                "websocket": "WS /api/live/{room_code}",
                "stats": "GET /api/live/stats",
            },
            "history": {
                "list": "GET /api/history",
                "stats": "GET /api/history/stats",
            },
        },
        "supported_languages": settings.SUPPORTED_LANGUAGES,
    }
