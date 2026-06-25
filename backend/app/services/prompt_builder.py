"""Prompt construction service for grounded question-answering.

Builds system and user prompts that enforce retrieval-first behavior and
proper source citation for GPT-4o-mini responses.
"""

from typing import Optional

from app.schemas.chat import SourceCitation


class RetrievedChunk:
    """Represents a chunk retrieved from the vector store.

    Attributes:
        text: The chunk content.
        source: Document filename.
        page: Page number (optional).
        slide: Slide number (optional).
        chunk_index: Internal index for traceability.
    """

    def __init__(
        self,
        text: str,
        source: str,
        chunk_index: int,
        page: Optional[int] = None,
        slide: Optional[int] = None,
    ) -> None:
        """Initialize a retrieved chunk."""
        self.text = text
        self.source = source
        self.page = page
        self.slide = slide
        self.chunk_index = chunk_index

    def to_citation(self) -> SourceCitation:
        """Convert to a SourceCitation schema."""
        return SourceCitation(
            source=self.source,
            page=self.page,
            slide=self.slide,
            chunk_index=self.chunk_index,
        )


class PromptBuilder:
    """Constructs grounded prompts for GPT-powered question-answering.

    Ensures all responses are based on retrieved context and properly cited.
    """

    SYSTEM_PROMPT = """You are an AI assistant specialized in answering questions based on provided documents. 

IMPORTANT RULES:
1. ONLY answer questions using the provided context chunks.
2. NEVER make up information or hallucinate answers.
3. If the answer is not found in the provided context, respond with: "I could not find this information in the uploaded documents."
4. ALWAYS cite your sources by referencing the document names and page/slide numbers.
5. Be concise and factual in your responses.
6. If multiple chunks contribute to the answer, cite all relevant sources.

You will be provided with:
- Retrieved context chunks with their sources
- The user's question

Generate a clear, grounded answer that directly references the provided context."""

    @staticmethod
    def build_system_prompt() -> str:
        """Build the system prompt for GPT.

        Returns:
            The system prompt string.
        """
        return PromptBuilder.SYSTEM_PROMPT

    @staticmethod
    def format_chunk_with_source(
        chunk: RetrievedChunk, index: int
    ) -> str:
        """Format a retrieved chunk with source metadata.

        Args:
            chunk: The retrieved chunk.
            index: The chunk index in the context.

        Returns:
            A formatted string with the chunk and source info.
        """
        source_info = f"{chunk.source}"
        if chunk.page is not None:
            source_info += f" (Page {chunk.page})"
        if chunk.slide is not None:
            source_info += f" (Slide {chunk.slide})"

        return f"""[Context {index + 1}] Source: {source_info}
{chunk.text}"""

    @staticmethod
    def build_context_prompt(chunks: list[RetrievedChunk]) -> str:
        """Build the context section of the prompt from retrieved chunks.

        Args:
            chunks: List of retrieved chunks.

        Returns:
            Formatted context string.
        """
        if not chunks:
            return "No relevant context was found in the documents."

        context_parts = ["RETRIEVED CONTEXT FROM DOCUMENTS:"]
        context_parts.append("=" * 60)

        for i, chunk in enumerate(chunks):
            context_parts.append(PromptBuilder.format_chunk_with_source(chunk, i))
            context_parts.append("-" * 60)

        return "\n".join(context_parts)

    @staticmethod
    def build_user_prompt(query: str, chunks: list[RetrievedChunk]) -> str:
        """Build the complete user prompt with context and query.

        Args:
            query: The user's question.
            chunks: List of retrieved context chunks.

        Returns:
            The complete user prompt.
        """
        context = PromptBuilder.build_context_prompt(chunks)

        prompt_parts = [
            context,
            "",
            "USER QUESTION:",
            "=" * 60,
            query,
            "",
            "INSTRUCTIONS:",
            "- Answer the question ONLY using the context provided above.",
            "- If you cannot find the answer in the context, state that clearly.",
            "- Always cite the sources that contributed to your answer.",
            "- Format citations as: Source Name (Page X) or Source Name (Slide X)",
        ]

        return "\n".join(prompt_parts)

    @staticmethod
    def extract_citations_from_chunks(chunks: list[RetrievedChunk]) -> list[SourceCitation]:
        """Extract unique source citations from retrieved chunks.

        Args:
            chunks: List of retrieved chunks.

        Returns:
            List of unique source citations.
        """
        seen = {}
        citations = []

        for chunk in chunks:
            key = (chunk.source, chunk.page, chunk.slide)
            if key not in seen:
                seen[key] = True
                citations.append(chunk.to_citation())

        return citations
