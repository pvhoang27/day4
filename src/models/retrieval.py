"""Layer 3 — Retrieval / Ranking Service.

Primitive endpoint models:
  - SemanticSearchRequest / SemanticSearchResponse
  - KeywordSearchRequest / KeywordSearchResponse
  - HybridSearchRequest  / HybridSearchResponse  (semantic + keyword + optional rerank)
"""

from typing import Literal

from pydantic import BaseModel, Field

FusionMethod = Literal["linear", "rrf"]
"""Score fusion strategy for hybrid search.

* ``"linear"`` — weighted linear combination:
  ``alpha * sem_score + (1 - alpha) * kw_score``
* ``"rrf"``    — Reciprocal Rank Fusion (rank-based, score-scale invariant):
  ``Σ 1 / (k + rank(d))`` summed over all result lists.
"""

RerankMethod = Literal["cross-encoder", "rrf"]
"""Reranking strategy applied after initial retrieval.

* ``"cross-encoder"`` — re-scores results with a sentence-transformers CrossEncoder model.
* ``"rrf"``           — Reciprocal Rank Fusion; no model required, purely rank-based.
"""

_DEFAULT_CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class RerankConfig(BaseModel):
    """Reranking configuration applied after initial retrieval.

    Two strategies are supported:

    * ``method="cross-encoder"`` — loads a sentence-transformers CrossEncoder and
      re-scores every (query, passage) pair.  ``model`` defaults to
      ``cross-encoder/ms-marco-MiniLM-L-6-v2`` when not specified.

    * ``method="rrf"`` — Reciprocal Rank Fusion; no model required.  Uses
      ``rrf_k`` as the smoothing constant (default 60).
    """

    enabled: bool = Field(default=False, description="Apply reranking after retrieval.")
    method: RerankMethod = Field(
        default="cross-encoder",
        description=(
            "Reranking strategy. "
            "'cross-encoder' uses a neural model to re-score results. "
            "'rrf' applies Reciprocal Rank Fusion (rank-based, no model needed)."
        ),
    )
    model: str | None = Field(
        default=None,
        description=(
            "Cross-encoder model name. Only used when method='cross-encoder'. "
            f"Defaults to '{_DEFAULT_CROSS_ENCODER}' when omitted."
        ),
    )
    rrf_k: int = Field(
        default=60,
        ge=1,
        description=(
            "Smoothing constant for RRF reranking: score = Σ 1/(k + rank). "
            "Only used when method='rrf'. The canonical default is 60."
        ),
    )


class RetrievalResult(BaseModel):
    """A single ranked result surfaced by the retrieval service."""

    id: str = Field(..., description="Point UUID from the vector store.")
    text: str = Field(..., description="Source text stored at this point.")
    score: float = Field(..., description="Final relevance score after optional reranking.")
    metadata: dict = Field(
        default_factory=dict,
        description="Arbitrary metadata stored alongside the vector.",
    )


class SemanticSearchRequest(BaseModel):
    """Dense-vector (embedding) search request."""

    query: str = Field(..., description="Natural-language query string.")
    top_k: int = Field(default=10, ge=1, le=100, description="Maximum results to return.")
    filters: dict | None = Field(
        default=None,
        description=(
            "Key→value pairs applied as exact-match payload filters before scoring. "
            "Example: {'category': 'product', 'language': 'en'}."
        ),
    )


class SemanticSearchResponse(BaseModel):
    """Results from a semantic (dense-vector) search."""

    results: list[RetrievalResult] = Field(..., description="Results sorted by score descending.")
    query: str = Field(..., description="Echo of the original query for traceability.")
    collections: list[str] = Field(..., description="Collections that were searched.")


class KeywordSearchRequest(BaseModel):
    """Full-text keyword search request."""

    query: str = Field(..., description="Natural-language query string.")
    top_k: int = Field(default=10, ge=1, le=100, description="Maximum results to return.")


class KeywordSearchResponse(BaseModel):
    """Results from a keyword (full-text) search."""

    results: list[RetrievalResult] = Field(..., description="Results sorted by score descending.")
    query: str = Field(..., description="Echo of the original query for traceability.")
    collections: list[str] = Field(..., description="Collections that were searched.")


class HybridSearchRequest(BaseModel):
    """Hybrid retrieval request: semantic + keyword fusion with optional cross-encoder rerank.

    Minimal usage::

        {"query": "bearing for M8 bolt", "top_k": 10}

    Full control::

        {
            "query": "bearing for M8 bolt",
            "top_k": 10,
            "filters": {"category": "mechanical"},
            "alpha": 0.5,
            "rerank": {
                "enabled": true,
                "method": "cross-encoder",
                "model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
            },
        }

    Using RRF reranking::

        {
            "query": "bearing for M8 bolt",
            "top_k": 10,
            "rerank": {"enabled": true, "method": "rrf", "rrf_k": 60},
        }
    """

    query: str = Field(..., description="Natural-language query string.")
    top_k: int = Field(default=10, ge=1, le=100, description="Maximum results to return.")
    filters: dict | None = Field(
        default=None,
        description=(
            "Key→value pairs applied as exact-match payload filters before scoring. "
            "Example: {'category': 'product', 'language': 'en'}."
        ),
    )
    alpha: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description=(
            "Score fusion weight. 1.0 = pure semantic, 0.0 = pure keyword, "
            "0 < alpha < 1 = hybrid blend of both. "
            "Only used when fusion_method='linear'."
        ),
    )
    fusion_method: FusionMethod = Field(
        default="linear",
        description=(
            "Score fusion strategy when both semantic and keyword results are available. "
            "'linear' applies alpha-weighted score blending. "
            "'rrf' applies Reciprocal Rank Fusion (rank-based, robust across score scales)."
        ),
    )
    rrf_k: int = Field(
        default=60,
        ge=1,
        description=(
            "Smoothing constant for RRF: score = 1 / (k + rank). "
            "Higher k reduces the impact of top ranks. "
            "Only used when fusion_method='rrf'. The canonical default is 60."
        ),
    )
    rerank: RerankConfig = Field(
        default_factory=RerankConfig,
        description="Cross-encoder reranking settings.",
    )


class HybridSearchResponse(BaseModel):
    """Final ranked results from the hybrid retrieval pipeline."""

    results: list[RetrievalResult] = Field(..., description="Results sorted by score descending.")
    query: str = Field(..., description="Echo of the original query for traceability.")
    collections: list[str] = Field(..., description="Collections that were searched.")
    reranked: bool = Field(..., description="True if cross-encoder reranking was applied.")
    alpha: float = Field(..., description="Score fusion weight used in this request.")
    fusion_method: FusionMethod | None = Field(
        default=None,
        description="Score fusion strategy that was applied ('linear' or 'rrf'). "
        "None when returned by older services that don't support this field.",
    )
