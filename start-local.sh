#!/usr/bin/env bash
# Local development startup script
# Usage: ./start-local.sh [bot|api|worker|all]
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
MODE="${1:-all}"

start_api() {
  echo "Starting API service..."
  cd "$ROOT/apps/api"
  .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
}

start_worker() {
  echo "Starting Worker service..."
  cd "$ROOT/apps/worker"
  .venv/bin/python3 -m app.worker
}

start_bot() {
  echo "Starting Discord Bot..."
  cd "$ROOT/apps/bot"
  node dist/index.js
}

case "$MODE" in
  api)
    start_api
    ;;
  worker)
    start_worker
    ;;
  bot)
    start_bot
    ;;
  all)
    echo "Starting all services in background tabs..."
    echo "  Press Ctrl+C in each terminal to stop."
    echo ""
    echo "Run each in a separate terminal:"
    echo "  Terminal 1:  ./start-local.sh api"
    echo "  Terminal 2:  ./start-local.sh worker"
    echo "  Terminal 3:  ./start-local.sh bot"
    ;;
esac
