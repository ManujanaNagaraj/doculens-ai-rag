"""TXT parser implementation.

Plain text files are read as UTF-8 and returned as one parser-level ``Chunk``.
Line breaks are preserved exactly so downstream chunking can make its own
structure-aware decisions.
"""

from pathlib import Path

from app.schemas.document import Chunk, DocumentMetadata
from app.services.parsers.base import BaseDocumentParser


class TXTParser(BaseDocumentParser):
    """Parse TXT files while preserving line breaks."""

    def parse(self, file_path: Path) -> list[Chunk]:
        """Return the full text file as a single chunk."""

        path = Path(file_path)
        text = path.read_text(encoding="utf-8")

        return [
            Chunk(
                text=text,
                metadata=DocumentMetadata(
                    file_name=path.name,
                    document_type="txt",
                ),
            )
        ]
