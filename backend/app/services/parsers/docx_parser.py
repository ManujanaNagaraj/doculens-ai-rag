"""DOCX parser implementation.

python-docx is used to read paragraph and table text from Word documents. The
parser returns one document-level ``Chunk`` because semantic chunking is handled
by a later service.
"""

from pathlib import Path

from docx import Document

from app.schemas.document import Chunk, DocumentMetadata
from app.services.parsers.base import BaseDocumentParser


class DOCXParser(BaseDocumentParser):
    """Parse DOCX files into a document-level text chunk."""

    def parse(self, file_path: Path) -> list[Chunk]:
        """Extract paragraph and table text from a DOCX file."""

        path = Path(file_path)
        document = Document(path)
        text_parts: list[str] = []

        text_parts.extend(paragraph.text for paragraph in document.paragraphs)

        for table in document.tables:
            for row in table.rows:
                row_text = "\t".join(cell.text for cell in row.cells)
                text_parts.append(row_text)

        return [
            Chunk(
                text="\n".join(text_parts),
                metadata=DocumentMetadata(
                    file_name=path.name,
                    document_type="docx",
                ),
            )
        ]
