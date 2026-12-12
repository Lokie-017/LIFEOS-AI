from fastapi import APIRouter

from backend.config import settings


router = APIRouter()


@router.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "LIFEOS AI",
        "version": settings.APP_VERSION,
    }
