import hashlib
import random

import structlog

from src.config.settings import settings
from src.models.s1_ir import IRSearchRequest
from src.models.s6_bfm_search import BFMSearchRequest, BFMSearchResponse, Supplier
from src.services.s1_bfm_ir import search_ir

logger = structlog.get_logger()


def get_collection_for_intent(intent: str | None) -> list[str]:
    if intent == "find_suppliers":
        return settings.supplier_collection
    elif intent == "find_buyers":
        return settings.buyer_collection
    elif intent == "explore_market":
        return settings.explore_market_collection
    return settings.product_collection


def mock_supplier_search_engine(product_name: str, product_score: float) -> list[Supplier]:
    name_hash = hashlib.md5(product_name.encode()).hexdigest()

    suppliers = []
    for i in range(2):
        supplier_hash = hashlib.md5(f"{name_hash}_{i}".encode()).hexdigest()
        supplier_id = f"sup_{supplier_hash[:12]}"

        supplier_names = [
            f"Global {product_name.title()} Industries",
            f"Pacific {product_name.title()} Manufacturing",
        ]

        countries = ["China", "Germany", "USA", "Japan", "South Korea"]
        country_index = int(supplier_hash[0], 16) % len(countries)
        country = countries[country_index]

        random.seed(int(supplier_hash[:8], 16))
        score_multiplier = random.uniform(0.8, 1.0)
        supplier_score = round(product_score * score_multiplier, 3)

        suppliers.append(
            Supplier(
                id=supplier_id,
                name=supplier_names[i],
                country=country,
                product_match_score=supplier_score,
            )
        )

    return suppliers


async def search_bfm(request: BFMSearchRequest) -> BFMSearchResponse:
    logger.info("bfm_search_start", query=request.search_query[:100], intent=request.intent)

    collections = get_collection_for_intent(request.intent)

    ir_request = IRSearchRequest(
        text=request.search_query,
        top_k=request.top_k,
        alpha=0.5,
    )

    ir_response = await search_ir(ir_request, collections=collections)

    all_suppliers: list[Supplier] = []
    for result in ir_response.results:
        suppliers = mock_supplier_search_engine(result.product_name, result.score)
        all_suppliers.extend(suppliers)

    unique_suppliers: dict[str, Supplier] = {}
    for supplier in all_suppliers:
        if (
            supplier.id not in unique_suppliers
            or supplier.product_match_score > unique_suppliers[supplier.id].product_match_score
        ):
            unique_suppliers[supplier.id] = supplier

    sorted_suppliers = sorted(
        unique_suppliers.values(), key=lambda x: x.product_match_score, reverse=True
    )

    logger.info(
        "bfm_search_complete",
        supplier_count=len(sorted_suppliers),
        products=len(ir_response.product_names),
        collections=collections,
    )

    return BFMSearchResponse(
        suppliers=sorted_suppliers,
        products_found=ir_response.product_names,
        query=request.search_query,
        intent=request.intent,
    )
