"""Kafka event models for async processing."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field


class SearchEvent(BaseModel):
    """Event emitted when a search is performed."""

    query: str = Field(..., min_length=1, description="Search query")
    collections: list[str] | None = Field(None, description="Collection names")
    top_k: int = Field(..., ge=1, description="Max results")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="Event timestamp",
    )
