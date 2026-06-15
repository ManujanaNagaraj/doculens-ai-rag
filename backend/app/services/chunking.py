"""Chunking service.

This module owns the application-facing chunking API. Parsers return coarse
parser-level chunks, and this service will turn those chunks into smaller text
units suitable for retrieval without performing embeddings or vector writes.
"""

from pydantic import BaseModel, Field

from app.schemas.document import Chunk


class ChunkingConfig(BaseModel):
    """Runtime configuration for text chunking behavior."""

    chunk_size: int = Field(
        default=1_000,
        gt=0,
        description="Maximum target number of characters per output chunk.",
    )
    chunk_overlap: int = Field(
        default=150,
        ge=0,
        description="Number of characters to overlap between adjacent chunks.",
    )


class ChunkingService:
    """Service boundary for document chunking workflows."""

    def __init__(self, config: ChunkingConfig | None = None) -> None:
        self.config = config or ChunkingConfig()

    def split_chunks(self, chunks: list[Chunk]) -> list[Chunk]:
        """Split parser-level chunks into retrieval-ready chunks."""

        raise NotImplementedError("Recursive text splitting is implemented separately.")
