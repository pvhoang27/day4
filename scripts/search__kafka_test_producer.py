"""Standalone Kafka producer test script.

Usage:
    uv run python scripts/kafka_test_producer.py
    uv run python scripts/kafka_test_producer.py --topic search-events --count 10
"""

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from aiokafka import AIOKafkaProducer

from src.config.settings import settings


async def produce_messages(topic: str, count: int, bootstrap_servers: str) -> None:
    print("=== Kafka Producer Test ===")
    print(f"Bootstrap servers: {bootstrap_servers}")
    print(f"Topic: {topic}")
    print(f"Messages to send: {count}\n")

    producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers)

    try:
        print("Connecting to Kafka...")
        await producer.start()
        print("Connected!\n")

        for i in range(count):
            message = {
                "id": i + 1,
                "query": f"test query {i + 1}",
                "collection": "test-parts",
                "top_k": 10,
                "timestamp": datetime.now(UTC).isoformat(),
            }

            value = json.dumps(message).encode("utf-8")

            print(f"Sending message {i + 1}/{count}: {message['query']}")

            metadata = await producer.send_and_wait(topic, value)

            print(f"  -> Sent to partition {metadata.partition} at offset {metadata.offset}\n")

        print(f"Successfully sent {count} messages to topic '{topic}'")

    except Exception as e:
        print(f"Error: {e}")
        raise
    finally:
        print("\nClosing producer...")
        await producer.stop()
        print("Done.")


def main():
    parser = argparse.ArgumentParser(description="Test Kafka producer")
    parser.add_argument(
        "--topic",
        "-t",
        default=settings.kafka_search_topic,
        help=f"Kafka topic (default: {settings.kafka_search_topic})",
    )
    parser.add_argument(
        "--count",
        "-c",
        type=int,
        default=5,
        help="Number of messages to send (default: 5)",
    )
    parser.add_argument(
        "--bootstrap-servers",
        "-b",
        default=settings.kafka.broker_urls,
        help=f"Kafka bootstrap servers (default: {settings.kafka.broker_urls})",
    )
    args = parser.parse_args()

    asyncio.run(
        produce_messages(
            topic=args.topic,
            count=args.count,
            bootstrap_servers=args.bootstrap_servers,
        )
    )


if __name__ == "__main__":
    main()
