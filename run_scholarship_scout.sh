#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="/home/vivian/scholarship-scout"
LOG_DIR="$PROJECT_DIR/logs"

mkdir -p "$LOG_DIR"

LOG_FILE="$LOG_DIR/scheduled_$(date +%F).log"

# Save all output, including errors, in the daily log.
exec >> "$LOG_FILE" 2>&1

echo ""
echo "=================================================="
echo "Scholarship Scout started: $(date)"
echo "=================================================="

# Record whether the pipeline succeeds or fails.
trap 'status=$?; echo "Finished: $(date) | Exit status: $status"; echo "=================================================="; exit "$status"' EXIT

cd "$PROJECT_DIR"

# Run the complete pipeline using the project virtual environment.
"$PROJECT_DIR/.venv/bin/python" -u "$PROJECT_DIR/main.py"
