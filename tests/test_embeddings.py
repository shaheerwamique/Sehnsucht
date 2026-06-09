"""Unit tests for embeddings service."""

import pytest
import numpy as np

try:
    from backend.app.services.embeddings import EmbeddingsService
except ImportError:
    pytest.skip("embeddings service not available", allow_module_level=True)


class TestEmbeddingsService:
    @pytest.fixture
    def service(self):
        return EmbeddingsService(model_name="all-MiniLM-L6-v2")

    def test_embed_single_text(self, service):
        """Test embedding a single text."""
        result = service.embed(["hello world"])
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], list)
        assert len(result[0]) == 384  # all-MiniLM-L6-v2 dimension

    def test_embed_multiple_texts(self, service):
        """Test embedding multiple texts."""
        texts = ["hello world", "goodbye world", "test"]
        result = service.embed(texts)
        assert len(result) == 3
        for vec in result:
            assert len(vec) == 384

    def test_embed_consistency(self, service):
        """Test that same text produces same embedding."""
        text = "test consistency"
        emb1 = service.embed([text])[0]
        emb2 = service.embed([text])[0]
        np.testing.assert_array_almost_equal(emb1, emb2)

    def test_embed_empty_list(self, service):
        """Test handling of empty list."""
        result = service.embed([])
        assert result == []
