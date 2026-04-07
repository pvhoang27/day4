#!/usr/bin/env bash
# scripts/run.sh — Run any project script and tee stdout+stderr to reports/.
#
# Usage:
#   bash scripts/run.sh scripts/<script>.py [args...]
#
# Examples:
#   bash scripts/run.sh scripts/smoke_test.py
#   bash scripts/run.sh scripts/smoke_test.py --base-url http://localhost:8000
#   bash scripts/run.sh scripts/load_test.py --requests 100 --concurrency 20
#   bash scripts/run.sh scripts/ingest_unspsc.py --dry-run
#   bash scripts/run.sh scripts/ingest_unspsc.py --collection unspsc-v2 --batch-size 200
#
# The report is written to:
#   reports/<script_name>_<YYYYMMDD_HHMMSS>.txt

set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: bash scripts/run.sh scripts/<script>.py [args...]" >&2
    exit 1
fi

SCRIPT="$1"; shift
NAME="$(basename "$SCRIPT" .py)"
REPORT="reports/${NAME}_$(date +%Y%m%d_%H%M%S).txt"

mkdir -p reports

echo "📄  Logging to → ${REPORT}"
python "$SCRIPT" "$@" 2>&1 | tee "$REPORT"
