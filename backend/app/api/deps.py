"""API dependency definitions.

FastAPI dependencies are centralized here so route modules can receive shared
runtime objects, such as settings, without importing global state directly.
"""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings


def get_app_settings() -> Settings:
    """Expose cached settings through FastAPI dependency injection."""

    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
