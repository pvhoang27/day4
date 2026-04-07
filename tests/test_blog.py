import pytest
from httpx import AsyncClient

from src.services.blog import blog_service


@pytest.fixture(autouse=True)
async def reset_blog_store() -> None:
    await blog_service.reset()


@pytest.mark.asyncio
async def test_create_blog_post(client: AsyncClient) -> None:
    payload = {
        "title": "Day 4 FastAPI",
        "content": "This is a practical CRUD session for intern training.",
        "author": "mentor",
        "tags": ["fastapi", "day4"],
    }

    response = await client.post("/blogs", json=payload, headers={"x-request-id": "r-001"})

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == payload["title"]
    assert "blog_client=training-client" in response.headers.get("set-cookie", "")


@pytest.mark.asyncio
async def test_list_blog_posts_with_pagination(client: AsyncClient) -> None:
    for index in range(1, 4):
        payload = {
            "title": f"Post {index}",
            "content": "A" * 20,
            "author": "mentor",
            "tags": ["training"],
        }
        await client.post("/blogs", json=payload)

    response = await client.get("/blogs?page=1&size=2")

    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["size"] == 2
    assert data["total"] == 3
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_get_update_delete_blog_post(client: AsyncClient) -> None:
    created = await client.post(
        "/blogs",
        json={
            "title": "Initial",
            "content": "Initial content for testing update flow.",
            "author": "mentor",
            "tags": ["initial"],
        },
    )
    post_id = created.json()["id"]

    get_response = await client.get(f"/blogs/{post_id}")
    assert get_response.status_code == 200
    assert get_response.json()["title"] == "Initial"

    update_response = await client.put(
        f"/blogs/{post_id}",
        json={"title": "Updated", "content": "Updated content is long enough."},
    )
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Updated"

    delete_response = await client.delete(f"/blogs/{post_id}")
    assert delete_response.status_code == 204

    missing_response = await client.get(f"/blogs/{post_id}")
    assert missing_response.status_code == 404


@pytest.mark.asyncio
async def test_create_blog_validation_error(client: AsyncClient) -> None:
    payload = {
        "title": "",
        "content": "short",
        "author": "mentor",
        "tags": [],
    }

    response = await client.post("/blogs", json=payload)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_blog_not_found_returns_404(client: AsyncClient) -> None:
    response = await client.get("/blogs/999")

    assert response.status_code == 404
