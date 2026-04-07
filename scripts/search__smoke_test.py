"""Smoke test for search API to validate basic functionality."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx


async def smoke_test():
    base_url = "http://localhost:8000"
    async with httpx.AsyncClient(base_url=base_url, timeout=30.0) as client:
        print("=== Smoke Test: Search API ===\n")

        response = await client.get("/search/health")
        print(f"Health check: {response.status_code} - {response.json()}")

        test_cases = [
            {
                "name": "Semantic search",
                "payload": {"query": "brake pad", "mode": "semantic", "top_k": 5},
            },
            {
                "name": "Keyword search",
                "payload": {"query": "brake pad", "mode": "keyword", "top_k": 5},
            },
            {
                "name": "Hybrid search (default)",
                "payload": {"query": "brake pad", "mode": "hybrid", "top_k": 5},
            },
            {
                "name": "Hybrid with custom alpha",
                "payload": {"query": "brake pad", "mode": "hybrid", "alpha": 0.5, "top_k": 5},
            },
        ]

        for test in test_cases:
            print(f"\n--- {test['name']} ---")
            try:
                response = await client.post("/search", json=test["payload"])
                print(f"Status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    print(f"Query: {data['query']}")
                    print(f"Collection: {data['collection']}")
                    print(f"Mode: {data['mode']}")
                    print(f"Results: {len(data['results'])}")
                    print(f"Reranked: {data['reranked']}")
                    if data["results"]:
                        top = data["results"][0]
                        print(f"Top result: {top['id']} (score: {top['score']:.4f})")
                else:
                    print(f"Error: {response.text}")
            except Exception as e:
                print(f"Failed: {e}")

        print("\n=== Smoke Test Complete ===")


if __name__ == "__main__":
    asyncio.run(smoke_test())
