"""Tests for s6_bfm_search service."""

from typing import Any

import pytest
from pytest_mock import MockerFixture

from src.models.s1_ir import IRSearchResponse, IRSearchResult
from src.models.s6_bfm_search import BFMSearchRequest, Supplier
from src.services import s6_bfm_search


@pytest.mark.asyncio
async def test_bfm_search_success_with_intent(mocker: MockerFixture) -> None:
    request = BFMSearchRequest(
        search_query="I need brake pads and oil filters",
        intent="find_suppliers",
        top_k=10,
    )

    mock_ir_response = IRSearchResponse(
        results=[
            IRSearchResult(
                id="brake_pad_1",
                score=0.95,
                text="High quality brake pad",
                metadata={"category": "parts"},
                product_name="brake pad",
            ),
            IRSearchResult(
                id="oil_filter_1",
                score=0.88,
                text="Premium oil filter",
                metadata={"category": "parts"},
                product_name="oil filter",
            ),
        ],
        product_names=["brake pad", "oil filter"],
        query="I need brake pads and oil filters",
        collections=["hscode_jina_v3"],
    )

    mocker.patch("src.services.s6_bfm_search.search_ir", return_value=mock_ir_response)

    response = await s6_bfm_search.search_bfm(request)

    assert response.query == "I need brake pads and oil filters"
    assert response.intent == "find_suppliers"
    assert len(response.products_found) == 2
    assert "brake pad" in response.products_found
    assert "oil filter" in response.products_found
    assert len(response.suppliers) == 4
    assert all(hasattr(s, "id") for s in response.suppliers)
    assert all(hasattr(s, "name") for s in response.suppliers)
    assert all(hasattr(s, "country") for s in response.suppliers)
    assert all(hasattr(s, "product_match_score") for s in response.suppliers)


@pytest.mark.asyncio
async def test_bfm_search_without_intent(mocker: MockerFixture) -> None:
    request = BFMSearchRequest(
        search_query="I need bearings",
        intent=None,
        top_k=10,
    )

    mock_ir_response = IRSearchResponse(
        results=[
            IRSearchResult(
                id="bearing_1",
                score=0.92,
                text="Deep groove ball bearing",
                metadata={"type": "ball"},
                product_name="bearing",
            ),
        ],
        product_names=["bearing"],
        query="I need bearings",
        collections=["hscode_jina_v3"],
    )

    mocker.patch("src.services.s6_bfm_search.search_ir", return_value=mock_ir_response)

    response = await s6_bfm_search.search_bfm(request)

    assert response.intent is None
    assert len(response.products_found) == 1
    assert len(response.suppliers) == 2


@pytest.mark.asyncio
async def test_bfm_search_no_products_found(mocker: MockerFixture) -> None:
    request = BFMSearchRequest(
        search_query="Random text with no products",
        intent="find_buyers",
        top_k=10,
    )

    mock_ir_response = IRSearchResponse(
        results=[],
        product_names=[],
        query="Random text with no products",
        collections=["hscode_jina_v3"],
    )

    mocker.patch("src.services.s6_bfm_search.search_ir", return_value=mock_ir_response)

    response = await s6_bfm_search.search_bfm(request)

    assert response.products_found == []
    assert response.suppliers == []
    assert response.query == "Random text with no products"


@pytest.mark.asyncio
async def test_bfm_search_multiple_products(mocker: MockerFixture) -> None:
    request = BFMSearchRequest(
        search_query="Need bolts, nuts, and washers",
        intent="explore_market",
        top_k=5,
    )

    mock_ir_response = IRSearchResponse(
        results=[
            IRSearchResult(
                id="bolt_1",
                score=0.90,
                text="Steel bolt M8",
                metadata={},
                product_name="bolt",
            ),
            IRSearchResult(
                id="nut_1",
                score=0.85,
                text="Hex nut M8",
                metadata={},
                product_name="nut",
            ),
            IRSearchResult(
                id="washer_1",
                score=0.80,
                text="Flat washer",
                metadata={},
                product_name="washer",
            ),
        ],
        product_names=["bolt", "nut", "washer"],
        query="Need bolts, nuts, and washers",
        collections=["hscode_jina_v3"],
    )

    mocker.patch("src.services.s6_bfm_search.search_ir", return_value=mock_ir_response)

    response = await s6_bfm_search.search_bfm(request)

    assert len(response.products_found) == 3
    assert len(response.suppliers) == 6


def test_mock_supplier_search_engine() -> None:
    suppliers = s6_bfm_search.mock_supplier_search_engine("brake pad", 0.95)

    assert len(suppliers) == 2
    assert all(isinstance(s, Supplier) for s in suppliers)

    for supplier in suppliers:
        assert supplier.id.startswith("sup_")
        assert len(supplier.id) == 16
        assert "Brake Pad" in supplier.name
        assert supplier.country in ["China", "Germany", "USA", "Japan", "South Korea"]
        assert 0.0 <= supplier.product_match_score <= 1.0
        assert supplier.product_match_score <= 0.95


def test_mock_supplier_search_engine_deterministic() -> None:
    suppliers1 = s6_bfm_search.mock_supplier_search_engine("bearing", 0.90)
    suppliers2 = s6_bfm_search.mock_supplier_search_engine("bearing", 0.90)

    assert suppliers1[0].id == suppliers2[0].id
    assert suppliers1[0].name == suppliers2[0].name
    assert suppliers1[0].country == suppliers2[0].country
    assert suppliers1[0].product_match_score == suppliers2[0].product_match_score


def test_get_collection_for_intent_find_suppliers() -> None:
    collection = s6_bfm_search.get_collection_for_intent("find_suppliers")
    assert collection == ["hscode_jina_v3"]


def test_get_collection_for_intent_find_buyers() -> None:
    collection = s6_bfm_search.get_collection_for_intent("find_buyers")
    assert collection == ["hscode_jina_v3"]


def test_get_collection_for_intent_explore_market() -> None:
    collection = s6_bfm_search.get_collection_for_intent("explore_market")
    assert collection == ["hscode_jina_v3"]


def test_get_collection_for_intent_none() -> None:
    collection = s6_bfm_search.get_collection_for_intent(None)
    assert collection == ["hscode_jina_v3"]


@pytest.mark.asyncio
async def test_bfm_search_suppliers_sorted_by_score(mocker: MockerFixture) -> None:
    request = BFMSearchRequest(
        search_query="test query",
        intent=None,
        top_k=10,
    )

    mock_ir_response = IRSearchResponse(
        results=[
            IRSearchResult(
                id="product_1",
                score=0.95,
                text="Product 1",
                metadata={},
                product_name="product a",
            ),
            IRSearchResult(
                id="product_2",
                score=0.85,
                text="Product 2",
                metadata={},
                product_name="product b",
            ),
        ],
        product_names=["product a", "product b"],
        query="test query",
        collections=["hscode_jina_v3"],
    )

    mocker.patch("src.services.s6_bfm_search.search_ir", return_value=mock_ir_response)

    response = await s6_bfm_search.search_bfm(request)

    scores = [s.product_match_score for s in response.suppliers]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_bfm_search_custom_top_k(mocker: MockerFixture) -> None:
    captured_requests: list[Any] = []

    def capture_ir_search(request: Any, collections: list[str] | None = None) -> Any:
        captured_requests.append(request)
        return IRSearchResponse(
            results=[],
            product_names=[],
            query=request.text,
            collections=["hscode_jina_v3"],
        )

    mocker.patch("src.services.s6_bfm_search.search_ir", side_effect=capture_ir_search)

    request = BFMSearchRequest(
        search_query="test",
        intent=None,
        top_k=25,
    )

    await s6_bfm_search.search_bfm(request)

    assert len(captured_requests) == 1
    assert captured_requests[0].top_k == 25


@pytest.mark.asyncio
async def test_bfm_search_score_calculation(mocker: MockerFixture) -> None:
    product_score = 0.90
    request = BFMSearchRequest(
        search_query="test",
        intent=None,
        top_k=10,
    )

    mock_ir_response = IRSearchResponse(
        results=[
            IRSearchResult(
                id="product_1",
                score=product_score,
                text="Test product",
                metadata={},
                product_name="test product",
            ),
        ],
        product_names=["test product"],
        query="test",
        collections=["hscode_jina_v3"],
    )

    mocker.patch("src.services.s6_bfm_search.search_ir", return_value=mock_ir_response)

    response = await s6_bfm_search.search_bfm(request)

    for supplier in response.suppliers:
        assert supplier.product_match_score <= product_score
        assert supplier.product_match_score >= product_score * 0.8
