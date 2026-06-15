"""Document parser package.

Parser implementations convert supported source files into the shared
``Chunk`` schema without performing semantic chunking, embeddings, retrieval, or
RAG work.
"""

from app.services.parsers.base import BaseDocumentParser
from app.services.parsers.parser_factory import ParserFactory, UnsupportedDocumentTypeError

__all__ = [
    "BaseDocumentParser",
    "ParserFactory",
    "UnsupportedDocumentTypeError",
]
