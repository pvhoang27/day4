from datetime import datetime

from pydantic import BaseModel, Field


class BlogPostCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=10)
    author: str = Field(..., min_length=1, max_length=100)
    tags: list[str] = Field(default_factory=list)


class BlogPostUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=10)
    tags: list[str] | None = Field(default=None)


class BlogPostResponse(BaseModel):
    id: int
    title: str
    content: str
    author: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class BlogListResponse(BaseModel):
    items: list[BlogPostResponse]
    page: int
    size: int
    total: int
