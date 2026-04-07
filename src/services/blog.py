from datetime import datetime, timezone

from src.models.blog import (
    BlogListResponse,
    BlogPostCreateRequest,
    BlogPostResponse,
    BlogPostUpdateRequest,
)


class BlogPostNotFoundError(Exception):
    def __init__(self, post_id: int) -> None:
        super().__init__(f"Blog post {post_id} not found")
        self.post_id = post_id


class BlogService:
    def __init__(self) -> None:
        self._posts: dict[int, BlogPostResponse] = {}
        self._next_id = 1

    async def create_post(self, payload: BlogPostCreateRequest) -> BlogPostResponse:
        now = datetime.now(timezone.utc)
        post = BlogPostResponse(
            id=self._next_id,
            title=payload.title.strip(),
            content=payload.content.strip(),
            author=payload.author.strip(),
            tags=payload.tags,
            created_at=now,
            updated_at=now,
        )
        self._posts[post.id] = post
        self._next_id += 1
        return post

    async def list_posts(self, page: int, size: int) -> BlogListResponse:
        posts = sorted(self._posts.values(), key=lambda item: item.created_at, reverse=True)
        total = len(posts)
        start = (page - 1) * size
        end = start + size
        return BlogListResponse(items=posts[start:end], page=page, size=size, total=total)

    async def get_post(self, post_id: int) -> BlogPostResponse:
        post = self._posts.get(post_id)
        if post is None:
            raise BlogPostNotFoundError(post_id)
        return post

    async def update_post(self, post_id: int, payload: BlogPostUpdateRequest) -> BlogPostResponse:
        current = self._posts.get(post_id)
        if current is None:
            raise BlogPostNotFoundError(post_id)

        updated_post = current.model_copy(
            update={
                "title": payload.title.strip() if payload.title is not None else current.title,
                "content": (
                    payload.content.strip() if payload.content is not None else current.content
                ),
                "tags": payload.tags if payload.tags is not None else current.tags,
                "updated_at": datetime.now(timezone.utc),
            }
        )
        self._posts[post_id] = updated_post
        return updated_post

    async def delete_post(self, post_id: int) -> None:
        if post_id not in self._posts:
            raise BlogPostNotFoundError(post_id)
        del self._posts[post_id]

    async def reset(self) -> None:
        self._posts.clear()
        self._next_id = 1


blog_service = BlogService()
