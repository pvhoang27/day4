"""Tests for search API endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    """Test the health check endpoint."""
    response = await client.get("/search/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "search"


@pytest.mark.asyncio
async def test_search_hybrid_mode(client: AsyncClient, mock_upstream_response):
    """Test hybrid search with linear fusion."""
    payload = {
        "query": "brake pad",
        "alpha": 0.7,
        "fusion_method": "linear",
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "brake pad"
    assert data["fusion_method"] == "linear"
    assert data["alpha"] == 0.7
    assert len(data["results"]) == 2


@pytest.mark.asyncio
async def test_search_with_rrf_fusion(client: AsyncClient, mock_upstream_response):
    """Test hybrid search with RRF fusion."""
    payload = {
        "query": "brake pad",
        "fusion_method": "rrf",
        "rrf_k": 60,
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["fusion_method"] == "rrf"


@pytest.mark.asyncio
async def test_search_with_filters(client: AsyncClient, mock_upstream_response):
    """Test search with filters."""
    payload = {
        "query": "brake pad",
        "filters": {"category": "brakes"},
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_search_with_rerank_disabled(client: AsyncClient, mock_upstream_response):
    """Test search with reranking disabled."""
    payload = {
        "query": "brake pad",
        "rerank": {"enabled": False},
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["reranked"] is False


@pytest.mark.asyncio
async def test_search_default_fusion_linear(client: AsyncClient, mock_upstream_response):
    """Test that linear is the default fusion method."""
    payload = {
        "query": "brake pad",
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["fusion_method"] == "linear"


@pytest.mark.asyncio
async def test_search_top_k_validation(client: AsyncClient):
    """Test top_k validation (must be between 1 and 100)."""
    payload = {
        "query": "brake pad",
        "top_k": 101,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_search_alpha_validation(client: AsyncClient):
    """Test alpha validation (must be between 0.0 and 1.0)."""
    payload = {
        "query": "brake pad",
        "alpha": 1.5,
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_search_with_rerank_enabled(client: AsyncClient, mock_upstream_response):
    """Test search with cross-encoder reranking enabled."""
    payload = {
        "query": "brake pad",
        "rerank": {
            "enabled": True,
            "method": "cross-encoder",
            "model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
        },
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_search_with_rrf_rerank(client: AsyncClient, mock_upstream_response):
    """Test search with RRF reranking enabled."""
    payload = {
        "query": "brake pad",
        "rerank": {"enabled": True, "method": "rrf", "rrf_k": 60},
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200
