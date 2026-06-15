"""PPTX parser implementation.

python-pptx is used to extract visible slide text and speaker notes. Each slide
becomes one parser-level ``Chunk`` with slide metadata preserved.
"""

from pathlib import Path

from pptx import Presentation

from app.schemas.document import Chunk, DocumentMetadata
from app.services.parsers.base import BaseDocumentParser


class PPTXParser(BaseDocumentParser):
    """Parse PPTX files into slide-level chunks."""

    def parse(self, file_path: Path) -> list[Chunk]:
        """Return one chunk per slide, including speaker notes when present."""

        path = Path(file_path)
        presentation = Presentation(path)
        chunks: list[Chunk] = []

        for slide_number, slide in enumerate(presentation.slides, start=1):
            text_parts = self._extract_slide_text(slide)
            notes_text = self._extract_speaker_notes(slide)

            if notes_text:
                text_parts.append(notes_text)

            chunks.append(
                Chunk(
                    text="\n".join(text_parts),
                    metadata=DocumentMetadata(
                        file_name=path.name,
                        document_type="pptx",
                        slide_number=slide_number,
                    ),
                )
            )

        return chunks

    @staticmethod
    def _extract_slide_text(slide) -> list[str]:
        """Extract visible text from text-bearing slide shapes."""

        text_parts: list[str] = []
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                text = shape.text.strip()
                if text:
                    text_parts.append(text)
        return text_parts

    @staticmethod
    def _extract_speaker_notes(slide) -> str:
        """Extract speaker notes when the slide has a notes section."""

        if not getattr(slide, "has_notes_slide", False):
            return ""

        notes_text_frame = slide.notes_slide.notes_text_frame
        if notes_text_frame is None:
            return ""

        return notes_text_frame.text.strip()
