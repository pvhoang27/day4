import asyncio
from typing import Any

import structlog
from httpx import AsyncClient

from src.config.settings import settings
from src.models.s1_ir import IRSearchRequest, IRSearchResponse, IRSearchResult

client = AsyncClient(base_url=settings.ai_services_url, timeout=60.0)

logger = structlog.get_logger()


async def extract_product_names(text: str) -> list[str]:
    response = await client.post("/rfq/parse/names", json={"text": text})
    response.raise_for_status()
    data = response.json()
    return data.get("product_names", [])


def postprocess_results(results: list[dict[str, Any]], product_name: str) -> list[IRSearchResult]:
    return [
        IRSearchResult(
            id=r["id"],
            score=r["score"],
            text=r.get("text") or r.get("payload", {}).get("text", ""),
            metadata=r.get("metadata") or r.get("payload", {}).get("metadata", {}),
            product_name=product_name,
        )
        for r in results
    ]


async def _search_product_in_collection(
    product_name: str, collection: str, request: IRSearchRequest
) -> list[IRSearchResult]:
    payload: dict[str, Any] = {
        "query": product_name,
        "top_k": request.top_k,
        "alpha": request.alpha,
        "rerank": {"enabled": False},
    }

    logger.info(
        "ir_search_product",
        product_name=product_name,
        collection=collection,
        top_k=request.top_k,
    )

    response = await client.post(f"/collections/{collection}/hybrid", json=payload)
    response.raise_for_status()
    data = response.json()

    return postprocess_results(data.get("results", []), product_name)


async def search_product(
    product_name: str, request: IRSearchRequest, collections: list[str]
) -> list[IRSearchResult]:
    per_col_results = await asyncio.gather(
        *[_search_product_in_collection(product_name, col, request) for col in collections]
    )
    # Flatten, deduplicate by id (keep highest score), then sort
    seen: dict[str, IRSearchResult] = {}
    for sublist in per_col_results:
        for r in sublist:
            if r.id not in seen or r.score > seen[r.id].score:
                seen[r.id] = r
    return sorted(seen.values(), key=lambda r: r.score, reverse=True)


async def search_ir(
    request: IRSearchRequest, collections: list[str] | None = None
) -> IRSearchResponse:
    if collections is None:
        collections = settings.product_collection

    logger.info("ir_search_start", text=request.text[:100])

    product_names = await extract_product_names(request.text)

    if not product_names:
        logger.warning("ir_search_no_products", text=request.text[:100])
        return IRSearchResponse(
            results=[],
            product_names=[],
            query=request.text,
            collections=collections,
        )

    logger.info("ir_search_products_extracted", product_names=product_names)

    search_tasks = [search_product(name, request, collections) for name in product_names]
    search_results = await asyncio.gather(*search_tasks, return_exceptions=True)

    all_results: list[IRSearchResult] = []
    for i, result in enumerate(search_results):
        if isinstance(result, Exception):
            logger.error(
                "ir_search_product_failed",
                product_name=product_names[i],
                error=str(result),
            )
        elif isinstance(result, list):
            all_results.extend(result)

    all_results.sort(key=lambda x: x.score, reverse=True)

    logger.info(
        "ir_search_complete",
        total_results=len(all_results),
        product_count=len(product_names),
    )

    return IRSearchResponse(
        results=all_results,
        product_names=product_names,
        query=request.text,
        collections=collections,
    )
