"""Standalone Kafka consumer test script.

Usage:
    uv run python scripts/kafka_test_consumer.py
    uv run python scripts/kafka_test_consumer.py --topic search-events --timeout 30
"""

import argparse
import asyncio
import json
import signal
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from aiokafka import AIOKafkaConsumer

from src.config.settings import settings

running = True


def signal_handler(sig, frame):
    global running
    print("\n\nStopping consumer...")
    running = False


async def consume_messages(
    topic: str,
    bootstrap_servers: str,
    group_id: str,
    timeout: int,
    from_beginning: bool,
) -> None:
    print("=== Kafka Consumer Test ===")
    print(f"Bootstrap servers: {bootstrap_servers}")
    print(f"Topic: {topic}")
    print(f"Group ID: {group_id}")
    print(f"Timeout: {timeout}s")
    print(f"From beginning: {from_beginning}\n")

    offset_reset = "earliest" if from_beginning else "latest"

    consumer = AIOKafkaConsumer(
        topic,
        bootstrap_servers=bootstrap_servers,
        group_id=group_id,
        auto_offset_reset=offset_reset,
        enable_auto_commit=True,
    )

    try:
        print("Connecting to Kafka...")
        await consumer.start()
        print("Connected! Waiting for messages...\n")

        message_count = 0
        start_time = asyncio.get_event_loop().time()

        async for msg in consumer:
            if not running:
                break

            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout:
                print(f"\nTimeout reached ({timeout}s)")
                break

            message_count += 1

            try:
                value = json.loads(msg.value.decode("utf-8"))
            except json.JSONDecodeError:
                value = msg.value.decode("utf-8")

            print(f"[{datetime.now(UTC).isoformat()}] Message #{message_count}")
            print(f"  Topic: {msg.topic}")
            print(f"  Partition: {msg.partition}")
            print(f"  Offset: {msg.offset}")
            print(f"  Key: {msg.key}")
            print(f"  Value: {json.dumps(value, indent=2)}\n")

        print(f"\nConsumed {message_count} messages")

    except Exception as e:
        print(f"Error: {e}")
        raise
    finally:
        print("\nClosing consumer...")
        await consumer.stop()
        print("Done.")


def main():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    parser = argparse.ArgumentParser(description="Test Kafka consumer")
    parser.add_argument(
        "--topic",
        "-t",
        default=settings.kafka_search_topic,
        help=f"Kafka topic (default: {settings.kafka_search_topic})",
    )
    parser.add_argument(
        "--group-id",
        "-g",
        default=f"test-consumer-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        help="Consumer group ID (default: unique timestamp-based)",
    )
    parser.add_argument(
        "--timeout",
        "-T",
        type=int,
        default=60,
        help="Maximum time to run in seconds (default: 60)",
    )
    parser.add_argument(
        "--from-beginning",
        "-f",
        action="store_true",
        help="Read messages from the beginning",
    )
    parser.add_argument(
        "--bootstrap-servers",
        "-b",
        default=settings.kafka.broker_urls,
        help=f"Kafka bootstrap servers (default: {settings.kafka.broker_urls})",
    )
    args = parser.parse_args()

    asyncio.run(
        consume_messages(
            topic=args.topic,
            bootstrap_servers=args.bootstrap_servers,
            group_id=args.group_id,
            timeout=args.timeout,
            from_beginning=args.from_beginning,
        )
    )


if __name__ == "__main__":
    main()
