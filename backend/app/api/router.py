"""Top-level API router composition.

This module collects public root-level endpoints and versioned API routers so
the application entrypoint only needs to include one router object.
"""

from fastapi import APIRouter

from app.api.v1.router import api_router as v1_api_router
from app.api.v1.endpoints.health import router as health_router


def get_api_router(api_v1_prefix: str) -> APIRouter:
    """Build the API router tree using the configured version prefix."""

    router = APIRouter()
    router.include_router(health_router)
    router.include_router(v1_api_router, prefix=api_v1_prefix)
    return router
