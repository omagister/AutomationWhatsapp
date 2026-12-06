"""
Health check endpoints
"""
from fastapi import APIRouter, HTTPException

from src.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Basic health check endpoint
    """
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/ready")
async def readiness_check():
    """
    Readiness check endpoint (checks dependencies)
    """
    try:
        # TODO: Check Redis
        # TODO: Check Database
        # TODO: Check LLM API
        
        return {
            "status": "ready",
            "redis": "ok",
            "database": "ok",
            "llm_api": "ok",
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/live")
async def liveness_check():
    """
    Liveness check endpoint (K8s/container health)
    """
    return {"status": "alive"}
