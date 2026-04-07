import asyncio
from typing import Any

import structlog
from httpx import AsyncClient

from src.config.settings import settings
from src.models.retrieval import (
    HybridSearchRequest,
    HybridSearchResponse,
    RetrievalResult,
)

client = AsyncClient(base_url=settings.ai_services_url, timeout=30.0)

logger = structlog.get_logger()


def preprocess_query(query: str) -> str:
    return query.strip()


def postprocess_results(results: list[dict[str, Any]]) -> list[RetrievalResult]:
    return [
        RetrievalResult(
            id=r["id"],
            score=r["score"],
            text=r.get("text") or r.get("payload", {}).get("text", ""),
            metadata=r.get("metadata") or r.get("payload", {}).get("metadata", {}),
        )
        for r in results
    ]


async def _search_one_collection(
    collection: str, query: str, request: HybridSearchRequest
) -> list[RetrievalResult]:
    payload: dict[str, Any] = {
        "query": query,
        "top_k": request.top_k,
        "alpha": request.alpha,
        "rerank": request.rerank.model_dump(),
    }
    if request.filters:
        payload["filters"] = request.filters

    logger.info(
        "search_request",
        query=query,
        collection=collection,
        fusion_method=request.fusion_method,
        top_k=request.top_k,
    )

    response = await client.post(
        f"/collections/{collection}/hybrid",
        json=payload,
    )
    response.raise_for_status()
    data = response.json()
    return postprocess_results(data.get("results", []))


async def search(request: HybridSearchRequest) -> HybridSearchResponse:
    query = preprocess_query(request.query)

    per_col_results = await asyncio.gather(
        *[_search_one_collection(col, query, request) for col in settings.product_collection]
    )

    all_results = [r for sublist in per_col_results for r in sublist]
    all_results.sort(key=lambda r: r.score, reverse=True)

    # Infer reranked/fusion_method from last upstream response (same config for all collections)
    # We pass the request's values directly since we control the upstream call params.
    return HybridSearchResponse(
        query=query,
        collections=settings.product_collection,
        results=all_results[: request.top_k],
        reranked=request.rerank.enabled,
        alpha=request.alpha,
        fusion_method=request.fusion_method,
    )
