"""Application configuration.

This module owns all environment-backed settings for the backend. Values are
loaded from the process environment first and then from ``backend/.env`` for
local development. No secrets should be hardcoded in source control.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"

# python-dotenv is used for local development ergonomics. Runtime platforms can
# still inject environment variables directly without needing a .env file.
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    """Typed runtime settings for the DocuLens API."""

    app_name: str = Field(default="DocuLens API", validation_alias="APP_NAME")
    app_version: str = Field(default="0.1.0", validation_alias="APP_VERSION")
    service_name: str = Field(default="doculens-api", validation_alias="SERVICE_NAME")
    app_env: Literal["local", "development", "staging", "production", "test"] = Field(
        default="local",
        validation_alias="APP_ENV",
    )
    api_v1_prefix: str = Field(default="/api/v1", validation_alias="API_V1_PREFIX")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173"],
        validation_alias=AliasChoices("CORS_ORIGINS", "FRONTEND_ORIGIN"),
    )
    cors_allow_credentials: bool = Field(
        default=True,
        validation_alias="CORS_ALLOW_CREDENTIALS",
    )
    cors_allow_methods: list[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias="CORS_ALLOW_METHODS",
    )
    cors_allow_headers: list[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias="CORS_ALLOW_HEADERS",
    )

    # OpenAI configuration
    openai_api_key: str = Field(
        default="",
        validation_alias="OPENAI_API_KEY",
        description="OpenAI API key for embeddings generation.",
    )
    openai_model: str = Field(
        default="text-embedding-3-small",
        validation_alias="OPENAI_EMBEDDING_MODEL",
        description="OpenAI embedding model to use.",
    )
    openai_embedding_batch_size: int = Field(
        default=100,
        validation_alias="OPENAI_EMBEDDING_BATCH_SIZE",
        description="Batch size for OpenAI embedding requests.",
    )

    # Qdrant configuration
    qdrant_url: str = Field(
        default="http://localhost:6333",
        validation_alias="QDRANT_URL",
        description="Qdrant vector database URL.",
    )
    qdrant_api_key: str | None = Field(
        default=None,
        validation_alias="QDRANT_API_KEY",
        description="Optional Qdrant API key for authentication.",
    )
    qdrant_collection_name: str = Field(
        default="documents",
        validation_alias="QDRANT_COLLECTION_NAME",
        description="Name of the Qdrant collection for document chunks.",
    )
    qdrant_vector_size: int = Field(
        default=1536,
        validation_alias="QDRANT_VECTOR_SIZE",
        description="Dimension size of embeddings (text-embedding-3-small = 1536).",
    )

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("api_v1_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        """Ensure route prefixes are mounted consistently."""

        if not value:
            return "/api/v1"
        return value if value.startswith("/") else f"/{value}"

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        """Normalize log levels before configuring Python logging."""

        return value.upper()

    @field_validator("cors_origins", "cors_allow_methods", "cors_allow_headers", mode="before")
    @classmethod
    def parse_csv_settings(cls, value: str | list[str]) -> list[str]:
        """Allow list settings to be provided as comma-separated env values."""

        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings for dependency injection."""

    return Settings()
