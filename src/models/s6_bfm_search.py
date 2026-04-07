from typing import Literal

from pydantic import BaseModel, Field


class BFMSearchRequest(BaseModel):
    search_query: str = Field(..., min_length=1, description="RFQ text")
    intent: Literal["find_suppliers", "find_buyers", "explore_market"] | None = Field(
        None, description="Search intent"
    )
    top_k: int = Field(default=10, ge=1, le=100, description="Max products per search")


class Supplier(BaseModel):
    id: str = Field(..., description="Supplier unique ID")
    name: str = Field(..., description="Supplier name")
    country: str = Field(..., description="Supplier country")
    product_match_score: float = Field(..., ge=0.0, le=1.0, description="Match relevance")


class BFMSearchResponse(BaseModel):
    suppliers: list[Supplier] = Field(..., description="Aggregated supplier list")
    products_found: list[str] = Field(..., description="Product names extracted")
    query: str = Field(..., description="Original RFQ text")
    intent: str | None = Field(..., description="Search intent used")
