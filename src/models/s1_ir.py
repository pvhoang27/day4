from pydantic import BaseModel, Field

from src.models.retrieval import RetrievalResult


class IRSearchRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Raw RFQ text to parse and search")
    top_k: int = Field(default=10, ge=1, le=100, description="Max results per product")
    alpha: float = Field(default=0.5, ge=0.0, le=1.0, description="Semantic/keyword blend weight")


class IRSearchResult(RetrievalResult):
    product_name: str = Field(..., description="Product name that matched this result")


class IRSearchResponse(BaseModel):
    results: list[IRSearchResult] = Field(..., description="Flat list of search results")
    product_names: list[str] = Field(..., description="Extracted product names from RFQ")
    query: str = Field(..., description="Original RFQ text")
    collections: list[str] = Field(..., description="Collections that were searched")
