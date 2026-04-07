import structlog

from src.models.retrieval import RerankConfig, RetrievalResult

logger = structlog.get_logger()


async def rerank(
    query: str,
    results: list[RetrievalResult],
    config: RerankConfig,
) -> list[RetrievalResult]:
    """Placeholder for ai-services rerank endpoint."""
    raise NotImplementedError("Reranking not yet available")
