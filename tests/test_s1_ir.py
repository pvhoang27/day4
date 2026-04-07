"""Tests for s1_bfm_ir intelligent retrieval service."""

from typing import Any

import pytest
from pytest_mock import MockerFixture

from src.models.s1_ir import IRSearchRequest
from src.services import s1_bfm_ir


@pytest.fixture
def mock_parse_empty_response(mocker: MockerFixture) -> MockerFixture:
    """Mock empty product names response."""
    return mocker.patch(
        "src.services.s1_bfm_ir.client.post",
        return_value=mocker.AsyncMock(
            json=lambda: {"product_names": []},
            raise_for_status=lambda: None,
        ),
    )


@pytest.mark.asyncio
async def test_search_ir_success(mocker: MockerFixture) -> None:
    """Test successful intelligent retrieval with multiple products."""
    request = IRSearchRequest(text="I need brake pads and oil filters", top_k=10, alpha=0.5)

    def side_effect(url: str, json: dict[str, Any] | None = None) -> Any:
        if "/rfq/parse/names" in url:
            return mocker.AsyncMock(
                json=lambda: {"product_names": ["brake pad", "oil filter"]},
                raise_for_status=lambda: None,
            )
        else:
            product_name = json["query"] if json else ""
            return mocker.AsyncMock(
                json=lambda: {
                    "results": [
                        {
                            "id": f"{product_name.replace(' ', '_')}_1",
                            "score": 0.95,
                            "text": f"High quality {product_name}",
                            "metadata": {"category": "parts"},
                        },
                    ]
                },
                raise_for_status=lambda: None,
            )

    mocker.patch("src.services.s1_bfm_ir.client.post", side_effect=side_effect)

    response = await s1_bfm_ir.search_ir(request)

    assert response.query == "I need brake pads and oil filters"
    assert len(response.product_names) == 2
    assert "brake pad" in response.product_names
    assert "oil filter" in response.product_names
    assert len(response.results) == 2
    assert all(hasattr(r, "product_name") for r in response.results)
    assert response.collections == ["hscode_jina_v3"]


@pytest.mark.asyncio
async def test_search_ir_no_products(mock_parse_empty_response: MockerFixture) -> None:
    """Test IR search when no products are extracted."""
    request = IRSearchRequest(text="Random text with no products", top_k=10, alpha=0.5)

    response = await s1_bfm_ir.search_ir(request)

    assert response.results == []
    assert response.product_names == []
    assert response.query == "Random text with no products"


@pytest.mark.asyncio
async def test_search_ir_single_product(mocker: MockerFixture) -> None:
    """Test IR search with a single product."""
    mocker.patch(
        "src.services.s1_bfm_ir.client.post",
        side_effect=lambda url, json=None: mocker.AsyncMock(
            json=lambda: (
                {"product_names": ["bearing"]}
                if "/parse/names" in url
                else {
                    "results": [
                        {
                            "id": "bearing_1",
                            "score": 0.92,
                            "text": "Deep groove ball bearing",
                            "metadata": {"type": "ball"},
                        }
                    ]
                }
            ),
            raise_for_status=lambda: None,
        ),
    )

    request = IRSearchRequest(text="I need a bearing", top_k=5, alpha=0.7)
    response = await s1_bfm_ir.search_ir(request)

    assert len(response.product_names) == 1
    assert response.product_names[0] == "bearing"
    assert len(response.results) == 1
    assert response.results[0].product_name == "bearing"
    assert response.results[0].score == 0.92


@pytest.mark.asyncio
async def test_search_ir_results_sorted_by_score(mocker: MockerFixture) -> None:
    """Test that results are sorted by score in descending order."""
    mocker.patch(
        "src.services.s1_bfm_ir.client.post",
        side_effect=lambda url, json=None: mocker.AsyncMock(
            json=lambda: (
                {"product_names": ["product_a", "product_b"]}
                if "/parse/names" in url
                else {
                    "results": [
                        {
                            "id": f"{json['query']}_low",
                            "score": 0.5,
                            "text": "Low score result",
                            "metadata": {},
                        },
                        {
                            "id": f"{json['query']}_high",
                            "score": 0.99,
                            "text": "High score result",
                            "metadata": {},
                        },
                    ]
                }
            ),
            raise_for_status=lambda: None,
        ),
    )

    request = IRSearchRequest(text="test query", top_k=10, alpha=0.5)
    response = await s1_bfm_ir.search_ir(request)

    scores = [r.score for r in response.results]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_search_ir_parse_failure(mocker: MockerFixture) -> None:
    """Test IR search when product name extraction fails."""
    mocker.patch(
        "src.services.s1_bfm_ir.client.post",
        return_value=mocker.AsyncMock(
            raise_for_status=mocker.MagicMock(side_effect=Exception("Upstream service unavailable"))
        ),
    )

    request = IRSearchRequest(text="I need parts", top_k=10, alpha=0.5)

    with pytest.raises(Exception, match="Upstream service unavailable"):
        await s1_bfm_ir.search_ir(request)


@pytest.mark.asyncio
async def test_search_ir_search_failure_continues(mocker: MockerFixture) -> None:
    """Test that search continues even if one product search fails."""

    def side_effect(url: str, json: dict[str, Any] | None = None) -> Any:
        if "/rfq/parse/names" in url:
            return mocker.AsyncMock(
                json=lambda: {"product_names": ["product_a", "product_b"]},
                raise_for_status=lambda: None,
            )
        else:
            product_name = json["query"] if json else ""
            if product_name == "product_a":
                return mocker.AsyncMock(
                    json=lambda: {
                        "results": [
                            {
                                "id": "product_a_1",
                                "score": 0.9,
                                "text": "Result for A",
                                "metadata": {},
                            }
                        ]
                    },
                    raise_for_status=lambda: None,
                )
            else:
                raise Exception("Search failed for product_b")

    mocker.patch(
        "src.services.s1_bfm_ir.client.post",
        side_effect=side_effect,
    )

    request = IRSearchRequest(text="test query", top_k=10, alpha=0.5)
    response = await s1_bfm_ir.search_ir(request)

    assert len(response.results) == 1
    assert response.results[0].product_name == "product_a"
    assert len(response.product_names) == 2


@pytest.mark.asyncio
async def test_search_ir_custom_top_k_and_alpha(mocker: MockerFixture) -> None:
    """Test that custom top_k and alpha are passed to search."""
    captured_payloads: list[dict[str, Any]] = []

    def capture_post(url: str, json: dict[str, Any] | None = None) -> Any:
        captured_payloads.append({"url": url, "json": json})
        if "/rfq/parse/names" in url:
            return mocker.AsyncMock(
                json=lambda: {"product_names": ["test"]},
                raise_for_status=lambda: None,
            )
        else:
            return mocker.AsyncMock(
                json=lambda: {"results": []},
                raise_for_status=lambda: None,
            )

    mocker.patch("src.services.s1_bfm_ir.client.post", side_effect=capture_post)

    request = IRSearchRequest(text="test", top_k=25, alpha=0.8)
    await s1_bfm_ir.search_ir(request)

    search_payload = next(p for p in captured_payloads if "/collections/" in p["url"])
    assert search_payload["json"]["top_k"] == 25
    assert search_payload["json"]["alpha"] == 0.8
