"""Chunking service.

This module owns the application-facing chunking API. Parsers return coarse
parser-level chunks, and this service will turn those chunks into smaller text
units suitable for retrieval without performing embeddings or vector writes.
"""

from pydantic import BaseModel, Field

from app.schemas.document import Chunk
from app.services.recursive_text_splitter import RecursiveTextSplitter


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
        self.text_splitter = RecursiveTextSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
        )

    def split_chunks(self, chunks: list[Chunk]) -> list[Chunk]:
        """Split parser-level chunks into retrieval-ready chunks.
        
        Preserves document metadata with each output chunk while splitting
        large text segments into smaller, retrieval-sized units.
        """

        split_chunks: list[Chunk] = []
        for chunk in chunks:
            for text in self.text_splitter.split_text(chunk.text):
                split_chunks.append(Chunk(text=text, metadata=chunk.metadata))

        return split_chunks
