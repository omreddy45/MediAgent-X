"""Health check route."""

from fastapi import APIRouter
from config.settings import get_settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Returns system health status and version info."""
    settings = get_settings()
    return {
        "status": "ok",
        "version": settings.app_version,
        "environment": settings.app_env,
        "service": settings.app_title,
    }
