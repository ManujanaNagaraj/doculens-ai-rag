"""Document parser unit tests.

The tests cover the parser contract and metadata preservation without touching
embeddings, vector storage, retrieval, or RAG logic.
"""

from pathlib import Path

import fitz
import pytest
from docx import Document
from pptx import Presentation

from app.services.parsers import ParserFactory, UnsupportedDocumentTypeError
from app.services.parsers.docx_parser import DOCXParser
from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.pptx_parser import PPTXParser
from app.services.parsers.txt_parser import TXTParser


def test_txt_parser_preserves_line_breaks(tmp_path: Path) -> None:
    """TXT parsing should keep line breaks exactly as stored."""

    file_path = tmp_path / "notes.txt"
    file_path.write_text("alpha\nbeta\n\ngamma", encoding="utf-8")

    chunks = TXTParser().parse(file_path)

    assert len(chunks) == 1
    assert chunks[0].text == "alpha\nbeta\n\ngamma"
    assert chunks[0].metadata.file_name == "notes.txt"
    assert chunks[0].metadata.document_type == "txt"


def test_docx_parser_extracts_paragraphs_and_tables(tmp_path: Path) -> None:
    """DOCX parsing should return normalized text with source metadata."""

    file_path = tmp_path / "sample.docx"
    document = Document()
    document.add_paragraph("Executive summary")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Metric"
    table.cell(0, 1).text = "Value"
    document.save(file_path)

    chunks = DOCXParser().parse(file_path)

    assert len(chunks) == 1
    assert "Executive summary" in chunks[0].text
    assert "Metric\tValue" in chunks[0].text
    assert chunks[0].metadata.file_name == "sample.docx"
    assert chunks[0].metadata.document_type == "docx"


def test_pdf_parser_returns_page_level_chunks(tmp_path: Path) -> None:
    """PDF parsing should preserve one-based page numbers."""

    file_path = tmp_path / "sample.pdf"
    document = fitz.open()
    page_one = document.new_page()
    page_one.insert_text((72, 72), "First page")
    page_two = document.new_page()
    page_two.insert_text((72, 72), "Second page")
    document.save(file_path)
    document.close()

    chunks = PDFParser().parse(file_path)

    assert len(chunks) == 2
    assert "First page" in chunks[0].text
    assert chunks[0].metadata.page_number == 1
    assert "Second page" in chunks[1].text
    assert chunks[1].metadata.page_number == 2
    assert chunks[0].metadata.document_type == "pdf"


def test_pptx_parser_extracts_slide_text_and_notes(tmp_path: Path) -> None:
    """PPTX parsing should include visible slide text and speaker notes."""

    file_path = tmp_path / "sample.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Quarterly Review"
    slide.placeholders[1].text = "Revenue increased"
    slide.notes_slide.notes_text_frame.text = "Discuss regional performance"
    presentation.save(file_path)

    chunks = PPTXParser().parse(file_path)

    assert len(chunks) == 1
    assert "Quarterly Review" in chunks[0].text
    assert "Revenue increased" in chunks[0].text
    assert "Discuss regional performance" in chunks[0].text
    assert chunks[0].metadata.file_name == "sample.pptx"
    assert chunks[0].metadata.document_type == "pptx"
    assert chunks[0].metadata.slide_number == 1


@pytest.mark.parametrize(
    ("file_name", "parser_type"),
    [
        ("report.pdf", PDFParser),
        ("report.docx", DOCXParser),
        ("report.pptx", PPTXParser),
        ("report.txt", TXTParser),
        ("REPORT.PDF", PDFParser),
    ],
)
def test_parser_factory_selects_parser_by_extension(
    file_name: str,
    parser_type: type,
) -> None:
    """The factory should select parsers case-insensitively by extension."""

    parser = ParserFactory.get_parser(file_name)

    assert isinstance(parser, parser_type)


def test_parser_factory_rejects_unsupported_extensions() -> None:
    """Unsupported files should fail before ingestion begins."""

    with pytest.raises(UnsupportedDocumentTypeError):
        ParserFactory.get_parser("archive.csv")
