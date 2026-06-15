"""FastAPI application entrypoint.

Wire application configuration, middleware, health checks, and API routers here
when business logic is implemented.
"""

from fastapi import FastAPI

app = FastAPI(title="DocuLens API")

