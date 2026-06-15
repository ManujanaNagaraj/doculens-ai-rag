"""Base parser contract.

All document parsers implement this interface so the ingestion layer can handle
PDF, DOCX, PPTX, and TXT files through one stable abstraction.
"""

from abc import ABC, abstractmethod
from pathlib import Path

from app.schemas.document import Chunk


class BaseDocumentParser(ABC):
    """Abstract base class for supported document parsers."""

    @abstractmethod
    def parse(self, file_path: Path) -> list[Chunk]:
        """Extract parser-level text chunks from ``file_path``."""
