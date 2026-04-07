"""Quick Kafka integration test (assumes Kafka is already running).

This script tests both producer and consumer in a single process.

Usage:
    # First start Kafka via Docker:
    docker compose -f docker-compose.kafka.yml up -d

    # Then run this test:
    uv run python scripts/kafka_quick_test.py
"""

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from src.config.settings import settings


async def quick_test():
    topic = settings.kafka_search_topic
    bootstrap_servers = settings.kafka.broker_urls
    test_group_id = f"quick-test-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    print("=== Kafka Quick Test ===")
    print(f"Bootstrap servers: {bootstrap_servers}")
    print(f"Topic: {topic}")
    print(f"Group ID: {test_group_id}\n")

    received_messages = []
    test_messages = [
        {"query": "test message 1", "collection": "test", "top_k": 5},
        {"query": "test message 2", "collection": "test", "top_k": 10},
        {"query": "test message 3", "collection": "test", "top_k": 15},
    ]

    print("Step 1: Starting consumer...")
    consumer = AIOKafkaConsumer(
        topic,
        bootstrap_servers=bootstrap_servers,
        group_id=test_group_id,
        auto_offset_reset="latest",
        enable_auto_commit=True,
    )
    await consumer.start()
    print("Consumer started!\n")

    print("Step 2: Starting producer...")
    producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers)
    await producer.start()
    print("Producer started!\n")

    async def consume_task():
        async for msg in consumer:
            value = json.loads(msg.value.decode("utf-8"))
            received_messages.append(value)
            print(f"  Received: {value['query']}")
            if len(received_messages) >= len(test_messages):
                break

    print("Step 3: Sending messages...")
    for msg in test_messages:
        msg["timestamp"] = datetime.now(UTC).isoformat()
        await producer.send_and_wait(topic, json.dumps(msg).encode("utf-8"))
        print(f"  Sent: {msg['query']}")

    print("\nStep 4: Waiting for messages to be consumed...")

    try:
        await asyncio.wait_for(consume_task(), timeout=30)
    except TimeoutError:
        print("Timeout waiting for messages!")

    print("\n=== Results ===")
    print(f"Sent: {len(test_messages)} messages")
    print(f"Received: {len(received_messages)} messages")

    if len(received_messages) == len(test_messages):
        print("\n✓ SUCCESS: All messages were produced and consumed!")
    else:
        print("\n✗ FAILURE: Not all messages were received")
        print(f"  Expected: {len(test_messages)}")
        print(f"  Got: {len(received_messages)}")

    await producer.stop()
    await consumer.stop()
    print("\nDone.")


if __name__ == "__main__":
    asyncio.run(quick_test())
