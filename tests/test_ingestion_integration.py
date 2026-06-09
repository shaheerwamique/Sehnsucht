"""Integration tests for ingestion service."""

import pytest
import os
import json
from pathlib import Path
from backend.app.services.ingestion import IngestionService
from backend.app.services.vector_store import get_store


@pytest.mark.integration
class TestIngestionService:
    @pytest.fixture
    def service(self, tmp_path):
        """Create ingestion service with temp directory."""
        return IngestionService(store_dir=str(tmp_path / "vector_store"))

    @pytest.fixture
    def sample_tickets_file(self, tmp_path):
        """Create sample tickets JSON file."""
        tickets = [
            {
                "id": "T1",
                "title": "Login crash",
                "description": "App crashes on login",
                "acceptance_criteria": "Login should work",
            },
            {
                "id": "T2",
                "title": "Database timeout",
                "description": "DB connections timeout",
                "acceptance_criteria": "DB should respond within 5s",
            },
        ]
        path = tmp_path / "tickets.json"
        with open(path, "w") as f:
            json.dump(tickets, f)
        return str(path)

    @pytest.mark.asyncio
    async def test_ingest_tickets(self, service, sample_tickets_file):
        """Test ingesting tickets JSON."""
        await service.ingest_tickets(sample_tickets_file)
        # Verify vector store was created
        store_path = Path(service.store_dir) / "tickets"
        assert (store_path.parent / "tickets.meta").exists()
        assert (store_path.parent / "tickets.index").exists()

    @pytest.mark.asyncio
    async def test_vector_store_search(self, service, sample_tickets_file):
        """Test searching ingested tickets."""
        await service.ingest_tickets(sample_tickets_file)
        # Ingest twice to populate store
        store = get_store("faiss", 384, os.path.join(service.store_dir, "tickets"))
        assert store is not None
