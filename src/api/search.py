import structlog
from fastapi import APIRouter, HTTPException

from src.config.settings import settings
from src.deps.kafka import get_producer
from src.models.health import ServiceHealthResponse
from src.models.kafka import SearchEvent
from src.models.retrieval import HybridSearchRequest, HybridSearchResponse
from src.models.s6_bfm_search import BFMSearchRequest, BFMSearchResponse
from src.services.retrieval import search
from src.services.s6_bfm_search import search_bfm

router = APIRouter(prefix="/search", tags=["search"])
logger = structlog.get_logger()


@router.get("/health", response_model=ServiceHealthResponse)
async def health() -> ServiceHealthResponse:
    return ServiceHealthResponse(
        status="ok",
        service="search",
        detail={"product_collection": settings.product_collection},
    )


@router.post("", response_model=HybridSearchResponse)
async def search_endpoint(request: HybridSearchRequest) -> HybridSearchResponse:
    try:
        response = await search(request)
        logger.info("kafka_check", enabled=settings.kafka_enabled)
        if settings.kafka_enabled:
            logger.info("emitting_kafka_event", query=request.query)
            await _emit_search_event(request)
        return response
    except Exception as e:
        logger.error("search_endpoint_error", error=str(e))
        raise HTTPException(status_code=502, detail=f"Upstream error: {e}") from e


async def _emit_search_event(request: HybridSearchRequest) -> None:
    try:
        producer = await get_producer()
        event = SearchEvent(
            query=request.query,
            collections=settings.product_collection,
            top_k=request.top_k,
        )
        await producer.send_and_wait(
            settings.kafka_search_topic,
            event.model_dump_json().encode("utf-8"),
        )
        logger.info("search_event_emitted", query=request.query)
    except Exception as e:
        logger.error("kafka_emit_failed", error=str(e))


@router.post("/bfm", response_model=BFMSearchResponse)
async def bfm_search_endpoint(request: BFMSearchRequest) -> BFMSearchResponse:
    try:
        return await search_bfm(request)
    except Exception as e:
        logger.error("bfm_search_endpoint_error", error=str(e))
        raise HTTPException(status_code=502, detail=f"Upstream error: {e}") from e
