# Sprint 0 Overview

## Purpose
RAG search proxy service that forwards queries to ai-services backend.

## Architecture
```
Client → BFM Search (this service) → ai-services (embeddings + vector store)
```

## Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/search/health` | Health check |
| POST | `/search` | Search documents |

## Search Modes
- `semantic` - Vector similarity search
- `keyword` - BM25 text search
- `hybrid` - Combined (default, α=0.7)

## Configuration
| Env Var | Default | Description |
|---------|---------|-------------|
| `SEARCH_AI_SERVICES_URL` | `http://localhost:8001` | Backend URL |
| `SEARCH_DEFAULT_COLLECTION` | `parts` | Default collection |
| `SEARCH_LOG_LEVEL` | `INFO` | Log level |
