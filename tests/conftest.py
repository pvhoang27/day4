"""Pytest configuration and shared fixtures for tests."""

import asyncio
from collections.abc import AsyncGenerator, Generator
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from pytest_mock import MockerFixture

from src.api.app import create_app


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient]:
    """Create an async test client for the FastAPI app."""
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as test_client:
        yield test_client


@pytest.fixture
def event_loop() -> Generator[asyncio.AbstractEventLoop]:
    """Create an event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_upstream_response(mocker: MockerFixture) -> MockerFixture:
    """Mock the upstream ai-services search response."""
    return mocker.patch(
        "src.services.retrieval.client.post",
        return_value=mocker.AsyncMock(
            json=lambda: {
                "results": [
                    {
                        "id": "doc1",
                        "score": 0.95,
                        "text": "Brake pad for heavy duty trucks",
                        "metadata": {"category": "brakes"},
                    },
                    {
                        "id": "doc2",
                        "score": 0.87,
                        "text": "Ceramic brake pad kit",
                        "metadata": {"category": "brakes"},
                    },
                ]
            },
            raise_for_status=lambda: None,
        ),
    )


@pytest.fixture
def sample_search_request() -> dict:
    """Sample search request payload."""
    return {
        "query": "brake pad",
        "collection": "parts",
        "top_k": 10,
        "mode": "hybrid",
        "alpha": 0.7,
        "rerank": {"enabled": False},
    }


@pytest.fixture(autouse=True)
def disable_kafka(mocker: MockerFixture) -> MockerFixture:
    """Disable Kafka by default in tests."""
    return mocker.patch("src.config.settings.settings.kafka_enabled", False)


@pytest.fixture
def mock_kafka_producer(mocker: MockerFixture) -> AsyncMock:
    """Mock Kafka producer for testing event emission."""
    mock_producer = AsyncMock()
    mock_producer.send_and_wait = AsyncMock()
    mocker.patch("src.deps.kafka._producer", None)
    mocker.patch("src.deps.kafka._consumer", None)
    mocker.patch("src.api.search.get_producer", return_value=mock_producer)
    return mock_producer
