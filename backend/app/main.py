"""FastAPI application entrypoint.

This module builds the DocuLens API application and wires the production
foundation: typed settings, centralized logging, CORS, exception handling, and
router registration. Business features such as ingestion and retrieval are
intentionally not implemented here.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import get_api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.middleware import ExceptionHandlingMiddleware


def create_app() -> FastAPI:
    """Create and configure a FastAPI application instance.

    Keeping app construction in a factory makes the service easier to test and
    gives deployment tools a single, predictable import target.
    """

    settings = get_settings()
    configure_logging(settings)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="DocuLens document intelligence API.",
    )
    application.state.settings = settings

    application.add_middleware(
        ExceptionHandlingMiddleware,
        service_name=settings.service_name,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    application.include_router(get_api_router(settings.api_v1_prefix))
    return application


app = create_app()
