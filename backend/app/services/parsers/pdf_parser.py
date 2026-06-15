"""PDF parser implementation.

PyMuPDF is used to extract text one page at a time. Each PDF page becomes one
parser-level ``Chunk`` with the original file name, document type, and page
number preserved in metadata.
"""

from pathlib import Path

import fitz

from app.schemas.document import Chunk, DocumentMetadata
from app.services.parsers.base import BaseDocumentParser


class PDFParser(BaseDocumentParser):
    """Parse PDF files into page-level chunks."""

    def parse(self, file_path: Path) -> list[Chunk]:
        """Return one chunk per PDF page without semantic chunking."""

        path = Path(file_path)
        document = fitz.open(path)

        try:
            chunks: list[Chunk] = []
            for page_number, page in enumerate(document, start=1):
                chunks.append(
                    Chunk(
                        text=page.get_text("text"),
                        metadata=DocumentMetadata(
                            file_name=path.name,
                            document_type="pdf",
                            page_number=page_number,
                        ),
                    )
                )
            return chunks
        finally:
            document.close()
