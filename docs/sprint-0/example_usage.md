# Sprint 0 Example Usage

## Request Schema
```python
{
    "query": str,           # Required
    "collection": str,      # Optional, default: "parts"
    "top_k": int,           # Optional, default: 10, range: 1-100
    "mode": str,            # Optional, default: "hybrid"
    "alpha": float,         # Optional, default: 0.7, range: 0-1
    "filters": dict,        # Optional
    "rerank": {             # Optional
        "enabled": bool,    # default: false
        "model": str        # optional
    }
}
```

## Response Schema
```python
{
    "query": str,
    "collection": str,
    "mode": str,
    "results": [
        {
            "id": str,
            "score": float,
            "text": str,
            "metadata": dict
        }
    ],
    "reranked": bool
}
```

## Python Client
```python
import httpx

async def search(query: str, top_k: int = 10) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "http://localhost:8000/search",
            json={"query": query, "top_k": top_k}
        )
        return resp.json()
```
