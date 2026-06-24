"""Recursive text splitter.

This module contains a framework-neutral splitter that breaks text by natural
boundaries first, then falls back to character windows for very long spans. It
does not know about documents, embeddings, vector stores, or RAG.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RecursiveTextSplitter:
    """Split text into bounded character chunks with optional overlap."""

    chunk_size: int = 1_000
    chunk_overlap: int = 150
    separators: tuple[str, ...] = field(
        default=("\n\n", "\n", ". ", " ", ""),
    )

    def __post_init__(self) -> None:
        """Validate splitter configuration early."""

        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero.")
        if self.chunk_overlap < 0:
            raise ValueError("chunk_overlap must be zero or greater.")
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")

    def split_text(self, text: str) -> list[str]:
        """Split text into retrieval-sized chunks."""

        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        segments = self._split_recursively(text, self.separators)
        return self._merge_segments(segments)

    def _split_recursively(self, text: str, separators: tuple[str, ...]) -> list[str]:
        """Recursively split text using progressively smaller separators."""

        if len(text) <= self.chunk_size:
            return [text]

        separator = self._select_separator(text, separators)
        if separator == "":
            return self._split_by_character_window(text)

        next_separators = separators[separators.index(separator) + 1 :]
        pieces = self._split_and_keep_separator(text, separator)
        segments: list[str] = []

        for piece in pieces:
            if len(piece) <= self.chunk_size:
                segments.append(piece)
            else:
                segments.extend(self._split_recursively(piece, next_separators))

        return segments

    def _merge_segments(self, segments: list[str]) -> list[str]:
        """Merge small segments into chunks while respecting overlap."""

        chunks: list[str] = []
        current = ""

        for segment in segments:
            if not segment:
                continue

            if current and len(current) + len(segment) > self.chunk_size:
                chunks.append(current)
                overlap = current[-self.chunk_overlap :] if self.chunk_overlap else ""
                current = overlap + segment
            else:
                current += segment

            while len(current) > self.chunk_size:
                chunks.append(current[: self.chunk_size])
                start = self.chunk_size - self.chunk_overlap
                current = current[start:]

        if current:
            chunks.append(current)

        return chunks

    def _split_by_character_window(self, text: str) -> list[str]:
        """Fallback splitting for text without natural boundaries."""

        chunks: list[str] = []
        step = self.chunk_size - self.chunk_overlap

        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            if chunk:
                chunks.append(chunk)

        return chunks

    @staticmethod
    def _select_separator(text: str, separators: tuple[str, ...]) -> str:
        """Choose the first configured separator present in the text."""

        for separator in separators:
            if separator == "" or separator in text:
                return separator
        return ""

    @staticmethod
    def _split_and_keep_separator(text: str, separator: str) -> list[str]:
        """Split text while retaining the separator at original boundaries."""

        raw_pieces = text.split(separator)
        pieces: list[str] = []
        last_index = len(raw_pieces) - 1

        for index, piece in enumerate(raw_pieces):
            if index < last_index:
                pieces.append(piece + separator)
            elif piece:
                pieces.append(piece)

        return pieces
