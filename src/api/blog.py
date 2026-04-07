import structlog
from fastapi import APIRouter, Cookie, Header, HTTPException, Query, Response

from src.models.blog import (
    BlogListResponse,
    BlogPostCreateRequest,
    BlogPostResponse,
    BlogPostUpdateRequest,
)
from src.services.blog import BlogPostNotFoundError, blog_service

router = APIRouter(prefix="/blogs", tags=["blogs"])
logger = structlog.get_logger()


@router.post("", response_model=BlogPostResponse, status_code=201)
async def create_blog_post(
    payload: BlogPostCreateRequest,
    response: Response,
    x_request_id: str | None = Header(default=None),
    blog_client: str | None = Cookie(default=None),
) -> BlogPostResponse:
    post = await blog_service.create_post(payload)

    if blog_client is None:
        response.set_cookie(key="blog_client", value="training-client")

    logger.info("blog_post_created", post_id=post.id, request_id=x_request_id)
    return post


@router.get("", response_model=BlogListResponse)
async def list_blog_posts(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    x_request_id: str | None = Header(default=None),
) -> BlogListResponse:
    logger.info("blog_posts_listed", page=page, size=size, request_id=x_request_id)
    return await blog_service.list_posts(page=page, size=size)


@router.get("/{post_id}", response_model=BlogPostResponse)
async def get_blog_post(post_id: int) -> BlogPostResponse:
    try:
        return await blog_service.get_post(post_id)
    except BlogPostNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.put("/{post_id}", response_model=BlogPostResponse)
async def update_blog_post(post_id: int, payload: BlogPostUpdateRequest) -> BlogPostResponse:
    try:
        return await blog_service.update_post(post_id, payload)
    except BlogPostNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.delete("/{post_id}", status_code=204)
async def delete_blog_post(post_id: int) -> None:
    try:
        await blog_service.delete_post(post_id)
    except BlogPostNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
