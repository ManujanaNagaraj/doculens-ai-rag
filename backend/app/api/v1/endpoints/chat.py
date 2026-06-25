"""Chat endpoint for question-answering interactions.

Accepts user questions and coordinates RAG answer generation with source
citations using hybrid retrieval and GPT-4o-mini.
"""

import logging
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.api.deps import RAGPipelineDep
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.gpt_service import (
    GPTServiceConnectionError,
    GPTServiceRateLimitError,
    GPTServiceStatusError,
    GPTServiceTimeoutError,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


@router.post("/query", response_model=ChatResponse, summary="Answer a question")
async def query(
    request: ChatRequest,
    pipeline: RAGPipelineDep,
) -> ChatResponse:
    """Answer a user question using hybrid retrieval and GPT-4o-mini.

    Retrieves relevant context chunks from the document collection and uses
    GPT-4o-mini to generate a grounded answer with source citations.

    Args:
        request: The chat request containing the query and parameters.
        pipeline: RAG pipeline service (injected).
    Returns:
        ChatResponse with the answer and source citations.

    Raises:
        HTTPException: If query processing fails.
    """
    try:
        logger.info(f"Processing query: {request.query[:100]}")
        response = await pipeline.answer_question(
            query=request.query,
            top_k=request.top_k,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        logger.info(f"Query processed successfully: {len(response.sources)} sources cited")
        return response

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except GPTServiceRateLimitError as e:
        logger.warning("OpenAI rate limit while processing query")
        raise HTTPException(status_code=429, detail=str(e))
    except GPTServiceTimeoutError as e:
        logger.warning("OpenAI timeout while processing query")
        raise HTTPException(status_code=504, detail=str(e))
    except (GPTServiceConnectionError, GPTServiceStatusError) as e:
        logger.error("OpenAI failure while processing query", exc_info=True)
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to process query. Please try again later.",
        )


@router.post("/query/stream", summary="Stream answer to a question")
async def query_stream(
    request: ChatRequest,
    pipeline: RAGPipelineDep,
) -> StreamingResponse:
    """Stream the answer to a user question in real-time.

    Retrieves relevant context chunks and streams the GPT-4o-mini response,
    followed by source citations in JSON format.

    Args:
        request: The chat request containing the query and parameters.
        pipeline: RAG pipeline service (injected).
    Returns:
        StreamingResponse that yields answer chunks and citations.

    Raises:
        HTTPException: If query processing fails.
    """
    try:
        logger.info(f"Processing streaming query: {request.query[:100]}")

        async def response_generator() -> AsyncIterator[str]:
            """Generate streaming response chunks."""
            try:
                async for chunk in pipeline.answer_question_stream(
                    query=request.query,
                    top_k=request.top_k,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                ):
                    yield chunk
            except Exception as e:
                logger.error(f"Error during streaming: {e}", exc_info=True)
                yield f"\nError: Failed to generate response. {str(e)}"

        return StreamingResponse(
            response_generator(),
            media_type="text/event-stream",
        )

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error setting up streaming query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to set up streaming query. Please try again later.",
        )

