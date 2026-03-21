#!/usr/bin/env bash
# Start both the backend (uvicorn) and frontend (vite) dev servers.
# Usage: ./scripts/run_dev.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
    echo ""
    echo "Shutting down dev servers …"
    [[ -n "$BACKEND_PID" ]] && kill "$BACKEND_PID" 2>/dev/null && echo "  backend  (pid $BACKEND_PID) stopped"
    [[ -n "$FRONTEND_PID" ]] && kill "$FRONTEND_PID" 2>/dev/null && echo "  frontend (pid $FRONTEND_PID) stopped"
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# ── Backend ──────────────────────────────────────────────────────
echo "▶  Starting backend (uvicorn) …"
cd "$ROOT/backend"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "   backend pid: $BACKEND_PID"

# ── Frontend ─────────────────────────────────────────────────────
if [[ -d "$ROOT/frontend" ]]; then
    echo "▶  Starting frontend (npm run dev) …"
    cd "$ROOT/frontend"
    npm run dev -- --host 0.0.0.0 --port 5173 &
    FRONTEND_PID=$!
    echo "   frontend pid: $FRONTEND_PID"
else
    echo "⚠  frontend/ directory not found – skipping frontend"
fi

echo ""
echo "Dev servers running.  Press Ctrl-C to stop."
wait
