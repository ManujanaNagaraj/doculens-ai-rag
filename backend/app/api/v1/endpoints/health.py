"""Health endpoint.

This module exposes the lightweight liveness check used by local development,
container orchestration, and deployment platforms.
"""

from fastapi import APIRouter

from app.api.deps import SettingsDep
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(settings: SettingsDep) -> HealthResponse:
    """Return the service health status without touching external systems."""

    return HealthResponse(status="healthy", service=settings.service_name)
