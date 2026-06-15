"""Document schemas.

These Pydantic models define the normalized parser output shared by every
supported document type. Downstream ingestion, chunking, retrieval, and RAG
layers should depend on these schemas instead of parser-specific structures.
"""

from typing import Literal

from pydantic import BaseModel, Field


DocumentType = Literal["pdf", "docx", "pptx", "txt"]


class DocumentMetadata(BaseModel):
    """Source metadata preserved with every parser output chunk."""

    file_name: str = Field(description="Original source file name.")
    document_type: DocumentType = Field(description="Normalized document type.")
    page_number: int | None = Field(
        default=None,
        description="One-based source page number for PDF content.",
    )
    slide_number: int | None = Field(
        default=None,
        description="One-based source slide number for PPTX content.",
    )


class Chunk(BaseModel):
    """Normalized text unit returned by all document parsers.

    This is not a semantic chunk produced by a chunking strategy. It is the
    parser-level unit that will later be passed to a dedicated chunking service.
    """

    text: str = Field(description="Extracted text exactly as produced by parser.")
    metadata: DocumentMetadata
