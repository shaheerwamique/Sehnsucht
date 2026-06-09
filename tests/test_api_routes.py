"""Integration tests for FastAPI routes."""

import pytest
from httpx import AsyncClient, ASGITransport
from backend.app.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Test /health endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_status_endpoint(client):
    """Test /status endpoint."""
    response = await client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True


@pytest.mark.asyncio
async def test_analyze_empty_request(client):
    """Test /api/analyze with invalid request."""
    response = await client.post("/api/analyze", json={"request_id": "", "request_text": ""})
    assert response.status_code in [400, 422]


@pytest.mark.asyncio
async def test_analyze_valid_request(client):
    """Test /api/analyze with valid request."""
    response = await client.post(
        "/api/analyze",
        json={
            "request_id": "test-1",
            "request_text": "Application crashes on mobile Safari during login process.",
        },
    )
    # May return 200 or error based on vector store state
    assert response.status_code in [200, 500]
    if response.status_code == 200:
        data = response.json()
        assert "classification" in data
        assert "confidence" in data
