"""Integration tests for API endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport
from main import app


@pytest.fixture
def client():
    """Create test client."""
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_status_endpoint(client):
    """Test /status endpoint returns healthy."""
    response = await client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "llm_provider" in data
    assert "embedding_provider" in data
    assert "vector_db_provider" in data


@pytest.mark.asyncio
async def test_ask_invalid_url(client):
    """Test /ask with invalid URL."""
    response = await client.post(
        "/ask",
        json={
            "url": "ftp://invalid-scheme.com",
            "question": "test question",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_ask_empty_question(client):
    """Test /ask with empty question."""
    response = await client.post(
        "/ask",
        json={
            "url": "https://example.com",
            "question": "",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_ask_localhost_url(client):
    """Test /ask rejects localhost URLs."""
    response = await client.post(
        "/ask",
        json={
            "url": "http://localhost:8080/secret",
            "question": "test question",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_cache_delete(client):
    """Test /cache DELETE endpoint."""
    response = await client.delete("/cache")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"


@pytest.mark.asyncio
async def test_history_endpoint(client):
    """Test /history endpoint."""
    response = await client.get("/history")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
