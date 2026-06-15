"""Unit tests for document chunking service and recursive text splitter."""

import pytest

from app.schemas.document import Chunk, DocumentMetadata
from app.services.chunking import ChunkingConfig, ChunkingService
from app.services.recursive_text_splitter import RecursiveTextSplitter


class TestRecursiveTextSplitter:
    """Tests for RecursiveTextSplitter class."""

    def test_empty_text(self):
        """Test splitting empty text returns empty list."""
        splitter = RecursiveTextSplitter(chunk_size=100, chunk_overlap=10)
        result = splitter.split_text("")
        assert result == []

    def test_text_smaller_than_chunk_size(self):
        """Test text smaller than chunk_size is returned as single chunk."""
        splitter = RecursiveTextSplitter(chunk_size=100, chunk_overlap=10)
        text = "This is a small text."
        result = splitter.split_text(text)
        assert result == [text]

    def test_text_exactly_chunk_size(self):
        """Test text exactly matching chunk_size returns as single chunk."""
        splitter = RecursiveTextSplitter(chunk_size=20, chunk_overlap=0)
        text = "a" * 20
        result = splitter.split_text(text)
        assert result == [text]

    def test_split_by_paragraph_separator(self):
        """Test splitting respects paragraph boundaries."""
        splitter = RecursiveTextSplitter(chunk_size=50, chunk_overlap=0)
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        result = splitter.split_text(text)
        assert len(result) > 1
        assert all(len(chunk) <= 50 for chunk in result)

    def test_split_with_overlap(self):
        """Test that overlap is correctly applied between chunks."""
        splitter = RecursiveTextSplitter(chunk_size=30, chunk_overlap=10)
        text = "a" * 100
        result = splitter.split_text(text)
        
        # Verify chunks have overlap
        for i in range(len(result) - 1):
            # Last 10 chars of current chunk should match first 10 chars of next
            overlap = result[i][-10:]
            if overlap:
                assert result[i + 1].startswith(overlap)

    def test_chunk_size_validation(self):
        """Test that invalid chunk_size raises ValueError."""
        with pytest.raises(ValueError, match="chunk_size must be greater than zero"):
            RecursiveTextSplitter(chunk_size=0, chunk_overlap=0)
        
        with pytest.raises(ValueError, match="chunk_size must be greater than zero"):
            RecursiveTextSplitter(chunk_size=-1, chunk_overlap=0)

    def test_overlap_validation(self):
        """Test that invalid chunk_overlap raises ValueError."""
        with pytest.raises(ValueError, match="chunk_overlap must be zero or greater"):
            RecursiveTextSplitter(chunk_size=100, chunk_overlap=-1)
        
        with pytest.raises(ValueError, match="chunk_overlap must be smaller than chunk_size"):
            RecursiveTextSplitter(chunk_size=100, chunk_overlap=100)
        
        with pytest.raises(ValueError, match="chunk_overlap must be smaller than chunk_size"):
            RecursiveTextSplitter(chunk_size=100, chunk_overlap=101)

    def test_split_by_line_when_paragraphs_fail(self):
        """Test fallback to line-based splitting when paragraphs are too large."""
        splitter = RecursiveTextSplitter(chunk_size=20, chunk_overlap=0)
        text = "This is a very long line that exceeds the chunk size\nSecond line"
        result = splitter.split_text(text)
        assert all(len(chunk) <= 20 for chunk in result)

    def test_split_by_character_when_no_separators(self):
        """Test fallback to character-based splitting."""
        splitter = RecursiveTextSplitter(chunk_size=20, chunk_overlap=5)
        # Text with no natural separators
        text = "abcdefghijklmnopqrstuvwxyz" * 3
        result = splitter.split_text(text)
        assert all(len(chunk) <= 20 for chunk in result)

    def test_multiple_separators_progression(self):
        """Test that splitter progresses through separators."""
        splitter = RecursiveTextSplitter(chunk_size=30, chunk_overlap=0)
        text = "Para 1\n\nPara 2\n\nPara 3. Sentence 2. Sentence 3."
        result = splitter.split_text(text)
        assert len(result) > 0
        assert all(len(chunk) <= 30 for chunk in result)


class TestChunkingConfig:
    """Tests for ChunkingConfig class."""

    def test_default_config(self):
        """Test default configuration values."""
        config = ChunkingConfig()
        assert config.chunk_size == 1_000
        assert config.chunk_overlap == 150

    def test_custom_config(self):
        """Test custom configuration values."""
        config = ChunkingConfig(chunk_size=500, chunk_overlap=50)
        assert config.chunk_size == 500
        assert config.chunk_overlap == 50

    def test_config_validation(self):
        """Test that config validates chunk_size and chunk_overlap."""
        with pytest.raises(ValueError):
            ChunkingConfig(chunk_size=0)
        
        with pytest.raises(ValueError):
            ChunkingConfig(chunk_overlap=-1)


class TestChunkingService:
    """Tests for ChunkingService class."""

    @pytest.fixture
    def sample_metadata(self):
        """Create sample document metadata."""
        return DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
            page_number=1,
        )

    @pytest.fixture
    def chunking_service(self):
        """Create a chunking service with test configuration."""
        config = ChunkingConfig(chunk_size=100, chunk_overlap=20)
        return ChunkingService(config)

    def test_split_single_chunk(self, chunking_service, sample_metadata):
        """Test splitting a single chunk within size limit."""
        chunk = Chunk(text="Short text.", metadata=sample_metadata)
        result = chunking_service.split_chunks([chunk])
        assert len(result) == 1
        assert result[0].text == "Short text."
        assert result[0].metadata == sample_metadata

    def test_split_multiple_chunks(self, chunking_service, sample_metadata):
        """Test splitting multiple input chunks."""
        chunks = [
            Chunk(text="First chunk with some text.", metadata=sample_metadata),
            Chunk(text="Second chunk.", metadata=sample_metadata),
        ]
        result = chunking_service.split_chunks(chunks)
        assert len(result) >= 2
        assert all(isinstance(chunk, Chunk) for chunk in result)

    def test_metadata_preservation(self, chunking_service, sample_metadata):
        """Test that metadata is preserved after splitting."""
        long_text = "This is a test. " * 20
        chunk = Chunk(text=long_text, metadata=sample_metadata)
        result = chunking_service.split_chunks([chunk])
        
        assert len(result) > 1
        for split_chunk in result:
            assert split_chunk.metadata == sample_metadata
            assert split_chunk.metadata.file_name == "test.pdf"
            assert split_chunk.metadata.document_type == "pdf"
            assert split_chunk.metadata.page_number == 1

    def test_metadata_preservation_multiple_pages(self, chunking_service):
        """Test metadata preservation with different page numbers."""
        metadata_page1 = DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
            page_number=1,
        )
        metadata_page2 = DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
            page_number=2,
        )
        
        long_text = "This is test content. " * 20
        chunks = [
            Chunk(text=long_text, metadata=metadata_page1),
            Chunk(text=long_text, metadata=metadata_page2),
        ]
        result = chunking_service.split_chunks(chunks)
        
        # Each split chunk should maintain its source page metadata
        assert len(result) > 2
        for chunk in result:
            assert chunk.metadata.page_number in [1, 2]

    def test_empty_input(self, chunking_service):
        """Test splitting empty chunk list."""
        result = chunking_service.split_chunks([])
        assert result == []

    def test_chunk_size_respected(self, chunking_service):
        """Test that all output chunks respect configured size."""
        metadata = DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
            page_number=1,
        )
        long_text = "word " * 500  # Create very long text
        chunk = Chunk(text=long_text, metadata=metadata)
        result = chunking_service.split_chunks([chunk])
        
        assert all(len(chunk.text) <= 100 for chunk in result)

    def test_custom_chunk_size(self, sample_metadata):
        """Test chunking with custom size configuration."""
        config = ChunkingConfig(chunk_size=50, chunk_overlap=10)
        service = ChunkingService(config)
        
        long_text = "a" * 200
        chunk = Chunk(text=long_text, metadata=sample_metadata)
        result = service.split_chunks([chunk])
        
        assert all(len(chunk.text) <= 50 for chunk in result)

    def test_service_default_config(self, sample_metadata):
        """Test service uses default config when none provided."""
        service = ChunkingService()
        
        # Create a chunk that's larger than default chunk_size
        long_text = "This is test content. " * 100
        chunk = Chunk(text=long_text, metadata=sample_metadata)
        result = service.split_chunks([chunk])
        
        # Should be split according to default 1000 char size
        assert len(result) > 0
        assert all(len(chunk.text) <= 1000 for chunk in result)
