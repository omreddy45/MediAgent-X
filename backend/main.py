"""
MediAgent-X — FastAPI Application Entry Point

Creates the FastAPI app with CORS middleware, lifespan events,
and all API routes mounted under /api/v1.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config.settings import get_settings
from backend.routes import health
from backend.routes import register
from backend.routes import patient
from backend.routes import consult
from backend.routes import upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup & shutdown hooks."""
    settings = get_settings()
    print(f"🚀 MediAgent-X starting | env={settings.app_env} | port={settings.app_port}")
    print(f"🤖 LLM: {settings.llm_provider} / {settings.llm_model}")
    print(f"🔥 Firebase project: {settings.firebase_project_id}")

    # Initialize Firebase on startup
    from backend.utils.firebase import get_db
    get_db()

    yield
    print("🛑 MediAgent-X shutting down")


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        description="Multi-Agent, Context-Aware Healthcare AI System",
        lifespan=lifespan,
    )

    # ── Global exception handler for clean JSON responses ──
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Internal server error",
                "error": str(exc),
                "data": None,
            },
        )

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc):
        return JSONResponse(
            status_code=404,
            content={
                "success": False,
                "message": "Resource not found",
                "error": str(exc.detail) if hasattr(exc, "detail") else "Not found",
                "data": None,
            },
        )

    @app.exception_handler(422)
    async def validation_error_handler(request: Request, exc):
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "Validation error — check your request body",
                "error": str(exc),
                "data": None,
            },
        )

    # ── CORS ──
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Mount all routes under /api/v1 ──
    app.include_router(health.router,    prefix="/api/v1", tags=["Health"])
    app.include_router(register.router,  prefix="/api/v1", tags=["Registration"])
    app.include_router(patient.router,   prefix="/api/v1", tags=["Patients"])
    app.include_router(consult.router,   prefix="/api/v1", tags=["Consultation"])
    app.include_router(upload.router,    prefix="/api/v1", tags=["Upload"])

    return app


app = create_app()
