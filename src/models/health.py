"""Shared health-check models — reused by all four service layers."""

from pydantic import BaseModel, Field


class ServiceHealthResponse(BaseModel):
    """Generic health-check response.  Every layer's GET /health returns this."""

    status: str = Field(
        ...,
        description=(
            "'ok' when the service and its dependencies are reachable, "
            "'degraded' or 'not_found' otherwise."
        ),
    )
    service: str = Field(
        ...,
        description="Logical service name (embeddings / vector_store / retrieval / ingest).",
    )
    detail: dict = Field(
        default_factory=dict,
        description=(
            "Service-specific diagnostics (e.g. collection name, vector count, model loaded)."
        ),
    )
