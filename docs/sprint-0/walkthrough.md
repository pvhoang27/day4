# Sprint 0 Walkthrough

## Before
No search service existed. Direct integration with ai-services required.

## After
Unified search API with:
- Single `/search` endpoint
- Request/response validation
- Error handling with proper HTTP status codes

## What Works Now

### 1. Health Check
```bash
curl http://localhost:8000/search/health
# {"status": "ok", "service": "search"}
```

### 2. Basic Search
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "brake pad"}'
```

### 3. Hybrid Search with Filters
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "brake pad",
    "mode": "hybrid",
    "alpha": 0.8,
    "top_k": 20,
    "filters": {"category": "brakes"}
  }'
```

### 4. With Rerank (placeholder)
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "brake pad",
    "rerank": {"enabled": true, "model": "cross-encoder"}
  }'
```

## Testing

### Smoke Test
Validates basic functionality with all search modes:
```bash
uv run python scripts/smoke_test_search.py
```

Tests:
- Health endpoint
- Semantic, keyword, hybrid searches
- Custom alpha parameter

### Load Test
Measures performance under concurrent load:
```bash
uv run python scripts/load_test_search.py              # 500 requests, 50 concurrent
uv run python scripts/load_test_search.py -c 100 -t 1000  # Custom: 1000 requests, 100 concurrent
```

Metrics reported:
- Requests/sec throughput
- Latency: mean, median, min, max, p95
- Success/failure rate
