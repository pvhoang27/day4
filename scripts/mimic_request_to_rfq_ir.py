"""Mimic BE request to s1_bfm_ir (Intelligent Retrieval) service.

Usage:
    uv run python scripts/mimic_request_to_rfq_ir.py          # Uses mock data
    uv run python scripts/mimic_request_to_rfq_ir.py --live   # Calls real ai-services
"""

import argparse
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.s1_ir import IRSearchRequest, IRSearchResponse, IRSearchResult  # noqa: E402


def mock_search_ir(request: IRSearchRequest) -> IRSearchResponse:
    product_names = ["brake pad", "oil filter", "ball bearing"]

    results = [
        IRSearchResult(
            id="hscode_870830",
            score=0.95,
            text="Brake pads and linings for motor vehicles HS code 8708.30",
            metadata={"hscode": "8708.30", "category": "automotive"},
            product_name="brake pad",
        ),
        IRSearchResult(
            id="hscode_842123",
            score=0.89,
            text="Oil filters for internal combustion engines HS code 8421.23",
            metadata={"hscode": "8421.23", "category": "automotive"},
            product_name="oil filter",
        ),
        IRSearchResult(
            id="hscode_848210",
            score=0.92,
            text="Ball bearings HS code 8482.10",
            metadata={"hscode": "8482.10", "category": "mechanical"},
            product_name="ball bearing",
        ),
    ]

    return IRSearchResponse(
        results=results,
        product_names=product_names,
        query=request.text,
        collection="hscode",
    )


async def main() -> None:
    parser = argparse.ArgumentParser(description="Mimic BE request to S1 IR service")
    parser.add_argument("--live", action="store_true", help="Call real ai-services instead of mock")
    args = parser.parse_args()

    rfq_text = """
    RFQ #12345
    
    We need the following items:
    1. Brake pads for heavy duty trucks - 100 units
    2. Oil filter compatible with CAT engines - 50 units  
    3. Ball bearing 6205-2RS - 200 units
    
    Please provide pricing and delivery time.
    """

    request = IRSearchRequest(
        text=rfq_text,
        top_k=5,
        alpha=0.5,
    )

    print("=" * 60)
    print("S1 Intelligent Retrieval - RFQ Search")
    print("=" * 60)
    print(f"\nRFQ Text:\n{rfq_text.strip()}\n")
    print(f"Parameters: top_k={request.top_k}, alpha={request.alpha}")
    print(f"Mode: {'LIVE' if args.live else 'MOCK'}")
    print("-" * 60)

    if args.live:
        from src.services import s1_bfm_ir  # noqa: E402

        response = await s1_bfm_ir.search_ir(request)
    else:
        response = mock_search_ir(request)

    print(f"\nExtracted Product Names: {response.product_names}")
    print(f"Collection: {response.collection}")
    print(f"Total Results: {len(response.results)}")
    print("-" * 60)

    for i, result in enumerate(response.results, 1):
        print(f"\n[{i}] {result.product_name}")
        print(f"    ID: {result.id}")
        print(f"    Score: {result.score:.4f}")
        print(
            f"    Text: {result.text[:100]}..."
            if len(result.text) > 100
            else f"    Text: {result.text}"
        )
        if result.metadata:
            print(f"    Metadata: {result.metadata}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
