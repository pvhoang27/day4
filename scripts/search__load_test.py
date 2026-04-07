"""Load test for search API to validate performance under concurrent requests."""

import asyncio
import statistics
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx


async def send_request(client: httpx.AsyncClient, payload: dict[str, Any]) -> dict[str, Any]:
    """Send a single search request and return metrics."""
    start = time.time()
    try:
        response = await client.post("/search", json=payload)
        elapsed = time.time() - start
        return {
            "success": response.status_code == 200,
            "status_code": response.status_code,
            "elapsed": elapsed,
            "error": None,
        }
    except Exception as e:
        elapsed = time.time() - start
        return {
            "success": False,
            "status_code": None,
            "elapsed": elapsed,
            "error": str(e),
        }


async def load_test(
    concurrent_requests: int = 50,
    total_requests: int = 500,
    queries: list[str] | None = None,
):
    base_url = "http://localhost:8000"

    if queries is None:
        queries = [
            "brake pad",
            "oil filter",
            "spark plug",
            "air filter",
            "timing belt",
            "water pump",
            "alternator",
            "fuel pump",
            "starter motor",
            "radiator",
        ]

    print(f"=== Load Test: {total_requests} requests, {concurrent_requests} concurrent ===\n")

    async with httpx.AsyncClient(base_url=base_url, timeout=30.0) as client:
        results: list[dict[str, Any]] = []

        async def worker():
            while len(results) < total_requests:
                query = queries[len(results) % len(queries)]
                payload = {
                    "query": query,
                    "mode": "hybrid",
                    "alpha": 0.7,
                    "top_k": 10,
                }
                result = await send_request(client, payload)
                results.append(result)

        start_time = time.time()

        tasks = [worker() for _ in range(concurrent_requests)]
        await asyncio.gather(*tasks)

        total_time = time.time() - start_time

        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]

        print("\n=== Results ===")
        print(f"Total requests: {total_requests}")
        print(f"Concurrent: {concurrent_requests}")
        print(f"Total time: {total_time:.2f}s")
        print(f"Requests/sec: {total_requests / total_time:.2f}")

        print(f"\nSuccess: {len(successful)} ({len(successful) / total_requests * 100:.1f}%)")
        print(f"Failed: {len(failed)} ({len(failed) / total_requests * 100:.1f}%)")

        if successful:
            elapsed_times = [r["elapsed"] for r in successful]
            print("\nLatency (successful requests):")
            print(f"  Mean: {statistics.mean(elapsed_times) * 1000:.2f}ms")
            print(f"  Median: {statistics.median(elapsed_times) * 1000:.2f}ms")
            print(f"  Min: {min(elapsed_times) * 1000:.2f}ms")
            print(f"  Max: {max(elapsed_times) * 1000:.2f}ms")
            p95 = (
                statistics.quantiles(elapsed_times, n=20)[18]
                if len(elapsed_times) >= 20
                else max(elapsed_times)
            )
            print(f"  95th percentile: {p95 * 1000:.2f}ms")

        if failed:
            print("\nError details:")
            error_counts: dict[str, int] = {}
            for r in failed:
                error_counts[r["error"] or str(r["status_code"])] = (
                    error_counts.get(r["error"] or str(r["status_code"]), 0) + 1
                )
            for error, count in error_counts.items():
                print(f"  {error}: {count}")

        print("\n=== Load Test Complete ===")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load test for search API")
    parser.add_argument("--concurrent", "-c", type=int, default=50, help="Concurrent requests")
    parser.add_argument("--total", "-t", type=int, default=500, help="Total requests")
    args = parser.parse_args()

    asyncio.run(load_test(concurrent_requests=args.concurrent, total_requests=args.total))
