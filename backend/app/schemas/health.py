"""Health response schemas.

Schemas define the public shape of API responses and keep route handlers
explicit about what they return.
"""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response body returned by the ``GET /health`` endpoint."""

    status: str
    service: str
