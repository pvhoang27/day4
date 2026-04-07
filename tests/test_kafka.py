"""Tests for Kafka integration."""

import json
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from pydantic import ValidationError
from pytest_mock import MockerFixture

from src.models.kafka import SearchEvent


@pytest.mark.asyncio
async def test_search_event_model_defaults():
    """Test SearchEvent model with default values."""
    event = SearchEvent(query="brake pad", top_k=10)
    assert event.query == "brake pad"
    assert event.collections is None
    assert event.top_k == 10
    assert event.timestamp is not None


@pytest.mark.asyncio
async def test_search_event_model_with_collection():
    """Test SearchEvent model with collections specified."""
    event = SearchEvent(query="brake pad", collections=["parts"], top_k=5)
    assert event.query == "brake pad"
    assert event.collections == ["parts"]
    assert event.top_k == 5


@pytest.mark.asyncio
async def test_search_event_model_dump_json():
    """Test SearchEvent serialization to JSON."""
    event = SearchEvent(query="brake pad", collections=["parts"], top_k=10)
    json_str = event.model_dump_json()
    assert "brake pad" in json_str
    assert "parts" in json_str
    assert "10" in json_str


@pytest.mark.asyncio
async def test_search_event_query_validation():
    """Test SearchEvent query validation (min_length=1)."""
    with pytest.raises(ValidationError):
        SearchEvent(query="", top_k=10)


@pytest.mark.asyncio
async def test_search_event_top_k_validation():
    """Test SearchEvent top_k validation (ge=1)."""
    with pytest.raises(ValidationError):
        SearchEvent(query="brake pad", top_k=0)


@pytest.mark.asyncio
async def test_search_emits_kafka_event_when_enabled(
    client: AsyncClient,
    mock_upstream_response,
    mock_kafka_producer: AsyncMock,
    mocker: MockerFixture,
):
    """Test that search emits Kafka event when Kafka is enabled."""
    mocker.patch("src.config.settings.settings.kafka_enabled", True)

    payload = {
        "query": "brake pad",
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200

    mock_kafka_producer.send_and_wait.assert_called_once()
    call_args = mock_kafka_producer.send_and_wait.call_args
    assert call_args[0][0] == "search-events"
    event_data = json.loads(call_args[0][1].decode("utf-8"))
    assert event_data["query"] == "brake pad"
    assert event_data["top_k"] == 10


@pytest.mark.asyncio
async def test_search_no_kafka_event_when_disabled(
    client: AsyncClient,
    mock_upstream_response,
    mock_kafka_producer: AsyncMock,
):
    """Test that search does not emit Kafka event when Kafka is disabled."""
    payload = {
        "query": "brake pad",
        "top_k": 10,
    }
    response = await client.post("/search", json=payload)
    assert response.status_code == 200

    mock_kafka_producer.send_and_wait.assert_not_called()
