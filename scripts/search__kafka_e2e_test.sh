#!/usr/bin/env bash
#
# End-to-end Kafka integration test
# 
# Usage: ./scripts/kafka_e2e_test.sh [--skip-docker] [--skip-server]
#
# Report is written to: reports/search__kafka_e2e_test_<YYYYMMDD_HHMMSS>.txt
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

mkdir -p "$PROJECT_DIR/reports"
REPORT="$PROJECT_DIR/reports/search__kafka_e2e_test_$(date +%Y%m%d_%H%M%S).txt"

exec > >(tee -a "$REPORT") 2>&1

echo "📄 Logging to → ${REPORT}"
echo ""

SKIP_DOCKER=false
SKIP_SERVER=false

for arg in "$@"; do
    case $arg in
        --skip-docker) SKIP_DOCKER=true ;;
        --skip-server) SKIP_SERVER=true ;;
    esac
done

echo "=== Kafka E2E Test ==="
echo ""

cleanup() {
    echo ""
    echo "Cleaning up..."
    if [[ "$SKIP_DOCKER" == "false" ]]; then
        docker compose -f "$PROJECT_DIR/docker-compose.kafka.yml" down -v 2>/dev/null || true
    fi
    if [[ -n "$CONSUMER_PID" ]]; then
        kill $CONSUMER_PID 2>/dev/null || true
    fi
    if [[ "$SKIP_SERVER" == "false" && -n "$SERVER_PID" ]]; then
        kill $SERVER_PID 2>/dev/null || true
    fi
}

trap cleanup EXIT

if [[ "$SKIP_DOCKER" == "false" ]]; then
    echo "Step 1: Starting Kafka..."
    docker compose -f "$PROJECT_DIR/docker-compose.kafka.yml" up -d
    
    echo "Waiting for Kafka to be ready..."
    sleep 5
    
    for i in {1..30}; do
        if docker compose -f "$PROJECT_DIR/docker-compose.kafka.yml" exec -T kafka kafka-broker-api-versions --bootstrap-server localhost:9092 >/dev/null 2>&1; then
            echo "Kafka is ready!"
            break
        fi
        echo "Waiting for Kafka... ($i/30)"
        sleep 2
    done
else
    echo "Step 1: Skipping Docker (assuming Kafka is already running)"
fi

echo ""
echo "Step 2: Starting consumer in background..."
uv run python "$SCRIPT_DIR/search__kafka_test_consumer.py" --timeout 120 --group-id "e2e-test-$(date +%s)" &
CONSUMER_PID=$!

sleep 2

if [[ "$SKIP_SERVER" == "false" ]]; then
    echo ""
    echo "Step 3: Starting search service..."
    SEARCH_KAFKA_ENABLED=true uv run uvicorn main:app --host 0.0.0.0 --port 8000 &
    SERVER_PID=$!

    echo "Waiting for service to be ready..."
    for i in {1..30}; do
        if curl -s http://localhost:8000/search/health >/dev/null 2>&1; then
            echo "Service is ready!"
            break
        fi
        echo "Waiting for service... ($i/30)"
        sleep 1
    done
else
    echo ""
    echo "Step 3: Skipping server startup (assuming service is already running)"
fi

echo ""
echo "Step 4: Testing Kafka producer via search endpoint..."
RESPONSE=$(curl -s -X POST http://localhost:8000/search \
    -H "Content-Type: application/json" \
    -d '{"query": "e2e test brake pad", "collection": "unspsc", "top_k": 5}')

echo "Search response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"

echo ""
echo "Step 5: Sending additional test messages..."
uv run python "$SCRIPT_DIR/search__kafka_test_producer.py" --count 3

echo ""
echo "Step 6: Waiting for consumer to process messages..."
sleep 5

echo ""
echo "=== E2E Test Complete ==="
echo ""
echo "Check the consumer output above to verify messages were received."
echo "If you see messages with 'test query' and 'e2e test brake pad', Kafka is working!"
