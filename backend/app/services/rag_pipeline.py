"""RAG pipeline orchestration service.

Coordinates retrieval, prompt assembly, model calls, and citation formatting
for question answering.
"""

import logging
import json
import time
from typing import AsyncIterator, Optional

from app.core.config import Settings
from app.schemas.chat import ChatResponse, SourceCitation
from app.schemas.document import Chunk
from app.services.embeddings import EmbeddingService
from app.services.gpt_service import GPTService, GPTServiceConnectionError
from app.services.prompt_builder import PromptBuilder, RetrievedChunk
from app.services.retrieval import DenseResult, HybridRetriever, RRFResult

logger = logging.getLogger(__name__)

MISSING_CONTEXT_ANSWER = "I could not find this information in the uploaded documents."


class RAGPipeline:
    """Orchestrates the complete RAG question-answering pipeline.

    Coordinates:
    1. Chunk retrieval from hybrid retriever
    2. Prompt construction with context
    3. GPT response generation
    4. Source citation extraction
    """

    def __init__(
        self,
        settings: Settings,
        gpt_service: Optional[GPTService] = None,
        embedding_service: EmbeddingService | None = None,
        hybrid_retriever: HybridRetriever | None = None,
    ) -> None:
        """Initialize the RAG pipeline.

        Args:
            settings: Application settings.
            gpt_service: Optional GPT service instance (created if not provided).
            embedding_service: Service used to embed user queries for vector search.
            hybrid_retriever: Hybrid retrieval service combining BM25 and vector search.
        """
        self.settings = settings
        self.gpt_service = gpt_service or GPTService(settings)
        self.embedding_service = embedding_service
        self.hybrid_retriever = hybrid_retriever

    async def answer_question(
        self,
        query: str,
        top_k: int | None = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResponse:
        """Generate a grounded answer to a user question.

        Args:
            query: The user's question.
            top_k: Number of context chunks to retrieve.
            temperature: Optional override for sampling temperature.
            max_tokens: Optional override for max tokens.

        Returns:
            ChatResponse with answer and sources.

        Raises:
            ValueError: If no chunks are provided.
            Exception: If GPT service fails.
        """
        try:
            start_time = time.perf_counter()
            chunks = await self.retrieve_context(query=query, top_k=top_k)

            if not chunks:
                elapsed = time.perf_counter() - start_time
                self._log_query_result(query, 0, elapsed)
                return ChatResponse(
                    answer=MISSING_CONTEXT_ANSWER,
                    sources=[],
                    retrieval_count=0,
                    model=self.gpt_service.model,
                )

            system_prompt = PromptBuilder.build_system_prompt()
            user_prompt = PromptBuilder.build_user_prompt(query, chunks)

            answer = await self.gpt_service.generate_response(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            sources = PromptBuilder.extract_citations_from_chunks(chunks)
            answer = self._ensure_sources_in_answer(answer, sources)

            elapsed = time.perf_counter() - start_time
            self._log_query_result(query, len(chunks), elapsed)

            return ChatResponse(
                answer=answer,
                sources=sources,
                retrieval_count=len(chunks),
                model=self.gpt_service.model,
            )

        except Exception as e:
            logger.error(
                f"RAG pipeline failed for query: {query[:100]}",
                exc_info=True,
            )
            raise

    async def answer_question_stream(
        self,
        query: str,
        top_k: int | None = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Generate a streaming response to a user question.

        Yields the answer text chunk by chunk as it's generated, followed by
        a JSON object containing source citations.

        Args:
            query: The user's question.
            top_k: Number of context chunks to retrieve.
            temperature: Optional override for sampling temperature.
            max_tokens: Optional override for max tokens.

        Yields:
            Text chunks from the answer, then a JSON object with sources.

        Raises:
            ValueError: If no chunks are provided.
            Exception: If GPT service fails.
        """
        try:
            start_time = time.perf_counter()
            chunks = await self.retrieve_context(query=query, top_k=top_k)

            if not chunks:
                elapsed = time.perf_counter() - start_time
                self._log_query_result(query, 0, elapsed)
                sources = json.dumps(
                    {
                        "sources": [],
                        "retrieval_count": 0,
                        "model": self.gpt_service.model,
                    }
                )
                yield f"{MISSING_CONTEXT_ANSWER}\n"
                yield f"\n__SOURCES__\n{sources}"
                return

            system_prompt = PromptBuilder.build_system_prompt()
            user_prompt = PromptBuilder.build_user_prompt(query, chunks)
            sources = PromptBuilder.extract_citations_from_chunks(chunks)

            async for chunk in self.gpt_service.generate_response_stream(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            ):
                yield chunk

            yield "\n\n" + self._format_sources_block(sources)

            sources_json = json.dumps({
                "sources": [
                    {
                        "source": s.source,
                        "page": s.page,
                        "slide": s.slide,
                        "chunk_index": s.chunk_index,
                    }
                    for s in sources
                ],
                "retrieval_count": len(chunks),
                "model": self.gpt_service.model,
            })

            yield f"\n__SOURCES__\n{sources_json}"

            elapsed = time.perf_counter() - start_time
            self._log_query_result(query, len(chunks), elapsed)

        except Exception as e:
            logger.error(
                f"Streaming RAG pipeline failed for query: {query[:100]}",
                exc_info=True,
            )
            raise

    async def retrieve_context(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve context chunks before any model generation occurs."""

        if self.embedding_service is None or self.hybrid_retriever is None:
            raise RuntimeError("RAGPipeline requires embedding_service and hybrid_retriever")

        result_limit = top_k or self.settings.retrieval_top_k
        try:
            query_embedding = await self.embedding_service.embed_text(query)
        except Exception as exc:
            raise GPTServiceConnectionError("Failed to embed query for retrieval") from exc

        results = await self.hybrid_retriever.retrieve(
            query=query,
            query_embedding=query_embedding,
            top_k=result_limit,
        )
        return [
            retrieved_chunk
            for result in results
            if (retrieved_chunk := self._to_retrieved_chunk(result)) is not None
        ]

    @staticmethod
    def _to_retrieved_chunk(result: RRFResult) -> RetrievedChunk | None:
        """Convert fused retrieval results into prompt-builder chunks."""

        data = result.data
        if isinstance(data, Chunk):
            metadata = data.metadata
            return RetrievedChunk(
                text=data.text,
                source=metadata.file_name,
                page=metadata.page_number,
                slide=metadata.slide_number,
                chunk_index=result.rank,
            )

        if isinstance(data, DenseResult):
            metadata = data.metadata or {}
            source = (
                metadata.get("source")
                or metadata.get("file_name")
                or metadata.get("filename")
                or data.chunk_id
            )
            return RetrievedChunk(
                text=data.chunk_text,
                source=source,
                page=metadata.get("page_number") or metadata.get("page"),
                slide=metadata.get("slide_number") or metadata.get("slide"),
                chunk_index=metadata.get("chunk_index") or data.rank,
            )

        return None

    @staticmethod
    def _format_sources_block(sources: list[SourceCitation]) -> str:
        """Format source citations for inclusion in generated answers."""

        if not sources:
            return "Sources:\n"

        lines = ["Sources:"]
        for source in sources:
            location = ""
            if source.page is not None:
                location = f" (Page {source.page})"
            elif source.slide is not None:
                location = f" (Slide {source.slide})"
            lines.append(f"* {source.source}{location}")
        return "\n".join(lines)

    def _ensure_sources_in_answer(
        self,
        answer: str,
        sources: list[SourceCitation],
    ) -> str:
        """Guarantee non-streaming answers include human-readable citations."""

        if not sources or "Sources:" in answer:
            return answer
        return f"{answer.rstrip()}\n\n{self._format_sources_block(sources)}"

    @staticmethod
    def _log_query_result(query: str, retrieval_count: int, response_time: float) -> None:
        """Emit structured query pipeline telemetry."""

        logger.info(
            "rag_query_completed",
            extra={
                "query": query,
                "retrieval_count": retrieval_count,
                "response_time": response_time,
            },
        )

