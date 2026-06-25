"""Version 1 API router.

Feature routers for the first public API version will be registered here as the
backend grows. The health endpoint remains mounted at ``/health`` so deployment
platforms can probe the service without knowing API versioning details.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.evaluation import router as evaluation_router


api_router = APIRouter()
api_router.include_router(chat_router)
api_router.include_router(evaluation_router)
