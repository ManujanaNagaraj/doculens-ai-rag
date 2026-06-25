"""Chat schema for question-answering interactions.

Defines request and response schemas for the RAG-powered Q&A pipeline.
"""

from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request body for the chat/query endpoint.

    Attributes:
        query: The user's question or prompt.
        top_k: Number of context chunks to retrieve (default: 5).
        temperature: Sampling temperature for GPT (0.0-2.0, default: 0.7).
        max_tokens: Maximum tokens in the response (default: 1024).
    """

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User question or prompt",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of context chunks to retrieve",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for response generation",
    )
    max_tokens: int = Field(
        default=1024,
        ge=100,
        le=4096,
        description="Maximum tokens in the response",
    )


class SourceCitation(BaseModel):
    """Citation information for a source chunk.

    Attributes:
        source: The filename or document name.
        page: The page number (for PDFs or multi-page documents).
        slide: The slide number (for presentations).
        chunk_index: Internal chunk identifier for traceability.
    """

    source: str = Field(
        ...,
        description="Source document filename",
    )
    page: Optional[int] = Field(
        default=None,
        description="Page number in the source document",
    )
    slide: Optional[int] = Field(
        default=None,
        description="Slide number in presentation",
    )
    chunk_index: Optional[int] = Field(
        default=None,
        description="Internal chunk index for traceability",
    )


class ChatResponse(BaseModel):
    """Response body from the chat/query endpoint.

    Attributes:
        answer: The grounded answer to the user's question.
        sources: List of source citations used to generate the answer.
        retrieval_count: Number of chunks retrieved for context.
        model: The model used to generate the response.
    """

    answer: str = Field(
        ...,
        description="The answer to the user's question",
    )
    sources: list[SourceCitation] = Field(
        default_factory=list,
        description="Sources used to ground the answer",
    )
    retrieval_count: int = Field(
        default=0,
        ge=0,
        description="Number of chunks retrieved for context",
    )
    model: str = Field(
        default="gpt-4o-mini",
        description="The model used to generate the response",
    )

