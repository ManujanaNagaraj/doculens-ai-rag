"""Parser factory.

The factory selects a parser implementation from a file extension so ingestion
code does not need to know about concrete parser classes.
"""

from pathlib import Path

from app.services.parsers.base import BaseDocumentParser
from app.services.parsers.docx_parser import DOCXParser
from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.pptx_parser import PPTXParser
from app.services.parsers.txt_parser import TXTParser


class UnsupportedDocumentTypeError(ValueError):
    """Raised when no parser is registered for a file extension."""


class ParserFactory:
    """Create document parsers for supported file types."""

    _parsers: dict[str, type[BaseDocumentParser]] = {
        ".pdf": PDFParser,
        ".docx": DOCXParser,
        ".pptx": PPTXParser,
        ".txt": TXTParser,
    }

    @classmethod
    def get_parser(cls, file_path: str | Path) -> BaseDocumentParser:
        """Return a parser instance selected by file extension."""

        suffix = Path(file_path).suffix.lower()
        parser_class = cls._parsers.get(suffix)

        if parser_class is None:
            supported = ", ".join(sorted(cls._parsers))
            raise UnsupportedDocumentTypeError(
                f"Unsupported document type '{suffix or '<none>'}'. "
                f"Supported extensions: {supported}."
            )

        return parser_class()
