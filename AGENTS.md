# AGENTS.md

Guidelines for AI coding agents working in the ai-bfm-core-services repository.

## Project Overview

FastAPI-based RAG (Retrieval-Augmented Generation) platform with three layers:
- Layer 1: Embeddings (text → vector)
- Layer 2: Vector store (Qdrant wrapper)
- Layer 3: Search with optional reranking

Uses `uv` as the package manager. Python 3.12+.

## Commands

### Setup

```bash
uv sync                    # Install dependencies
uv sync --group dev        # Install dev dependencies
source .venv/bin/activate  # Activate virtual environment
```

### Running

```bash
uv run python main.py      # Run server with reload
uv run uvicorn main:app    # Alternative: run directly
```

### Testing

```bash
uv run pytest                           # Run all tests
uv run pytest tests/test_example.py     # Run single test file
uv run pytest tests/test_example.py::test_name  # Run single test
uv run pytest -v                        # Verbose output
uv run pytest --cov=src                 # With coverage
uv run pytest -k "search"               # Run tests matching pattern
```

### Linting & Formatting

```bash
uv run ruff check .        # Check for linting errors
uv run ruff check --fix .  # Auto-fix linting errors
uv run ruff format .       # Format code
```

### Type Checking

```bash
uv run mypy src            # Run type checker
```

### Pre-commit

```bash
uv run pre-commit run --all-files  # Run all hooks manually
```

## Code Style

### Formatting (Ruff/Black-style)

- Line length: 100 characters
- Indent: 4 spaces (no tabs)
- Quotes: Double quotes for strings
- Line endings: LF (`\n`)
- Trailing commas: Respect magic trailing comma

### Imports

Group imports in this order, separated by blank lines:

1. Standard library
2. Third-party packages
3. Local imports (`from src.`)

```python
import asyncio
from typing import Any

import structlog
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.config.settings import settings
from src.models.search import SearchRequest
```

- Use explicit imports: `from X import Y`
- Avoid `import *`
- Ruff handles import sorting (isort rules enabled)

### Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Modules | snake_case | `search.py`, `vector_store.py` |
| Functions | snake_case | `def search_records():` |
| Variables | snake_case | `top_k`, `collection_name` |
| Classes | PascalCase | `SearchRequest`, `VectorStore` |
| Constants | snake_case | `default_timeout`, `max_retries` |
| Private | Leading underscore | `_internal_helper()` |

### Type Annotations

Use Python 3.12+ syntax for type hints:

```python
def search(query: str, top_k: int = 10) -> SearchResponse:
    ...

def get_items(ids: list[str]) -> dict[str, Any]:
    ...

async def fetch_data(client: AsyncClient) -> list[SearchResult]:
    ...
```

- Use `|` for unions: `str | None` instead of `Optional[str]`
- Use `list[X]`, `dict[K, V]` instead of `List[X]`, `Dict[K, V]`
- Prefer explicit return types on public functions

### Pydantic Models

```python
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query")
    collection: str | None = Field(None, description="Collection name")
    top_k: int = Field(10, ge=1, le=100, description="Max results")
```

- Use `Field()` for validation and documentation
- Use `| None` and `= None` for optional fields
- Place models in `src/models/`

### Error Handling

In API endpoints, wrap service calls and convert to HTTPException:

```python
from fastapi import HTTPException


@router.post("/search")
async def search_endpoint(request: SearchRequest) -> SearchResponse:
    try:
        return await search(client, request)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Upstream error: {e}") from e
```

- Use exception chaining: `raise ... from e`
- HTTP status codes: 400 (bad request), 404 (not found), 502 (upstream error)

### Logging

Use structlog for all logging:

```python
import structlog

logger = structlog.get_logger()


async def process_query(query: str) -> None:
    logger.info("search_request", query=query, collection="parts")
    logger.error("search_failed", error=str(e), query=query)
```

- Use structured key-value pairs, not f-strings in log messages
- Log at appropriate levels: `debug`, `info`, `warning`, `error`

### FastAPI Patterns

**Router definition:**

```python
from fastapi import APIRouter

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/health")
async def health():
    return {"status": "ok", "service": "search"}


@router.post("", response_model=SearchResponse)
async def search_endpoint(request: SearchRequest) -> SearchResponse:
    ...
```

**Lifespan management:**

```python
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await client.aclose()
```

### Configuration

Use pydantic-settings in `src/config/settings.py`:

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    upstream_url: str = "http://localhost:8001"
    log_level: str = "INFO"

    model_config = {"env_prefix": "APP_", "env_file": ".env"}


settings = Settings()
```

- Environment variables override defaults
- Use `env_prefix` to namespace variables

### Dependency Injection

Place shared dependencies in `src/deps/`:

```python
http_client = AsyncClient(base_url=settings.upstream_url, timeout=30.0)


def get_http_client() -> AsyncClient:
    return http_client
```

### Testing Patterns

```python
import pytest
from httpx import AsyncClient, ASGITransport
from pytest_mock import MockerFixture

from src.api.app import create_app


@pytest.fixture
async def client():
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


@pytest.mark.asyncio
async def test_search_endpoint(client: AsyncClient):
    response = await client.post("/search", json={"query": "test"})
    assert response.status_code == 200
```

## Project Structure

```
src/
├── api/          FastAPI routers
├── config/       Pydantic Settings
├── core/         Exception hierarchy
├── deps/         Async singletons (clients, connections)
├── models/       Pydantic request/response types
├── services/     Business logic
└── utils/        Helper functions
tests/            Unit and integration tests
docs/             API documentation
```

## Before Committing

1. Run `uv run ruff format .` to format
2. Run `uv run ruff check --fix .` to fix lint issues
3. Run `uv run mypy src` to check types
4. Run `uv run pytest` to ensure tests pass
