#!/usr/bin/env bash
# run.sh — one-command launcher for the NephroPlus RRS prototype.
set -e
cd "$(dirname "$0")"

PORT="${PORT:-8200}"

# venv
if [ ! -d venv ]; then
  echo "→ Creating virtualenv…"
  python3 -m venv venv
  ./venv/bin/pip install -q -r requirements.txt
fi
source venv/bin/activate

# Ollama check (optional — fallback works without it)
if curl -s "http://localhost:11434/api/tags" >/dev/null 2>&1; then
  echo "✓ Ollama is running (better understanding)."
else
  echo "⚠ Ollama not running — keyword fallback will be used."
  echo "  To enable LLM:  ollama serve &   ollama pull qwen2.5"
fi

# free the port if busy
if lsof -ti:"$PORT" >/dev/null 2>&1; then
  echo "→ Port $PORT busy, freeing it…"
  lsof -ti:"$PORT" | xargs kill -9 2>/dev/null || true
  sleep 1
fi

echo ""
echo "════════════════════════════════════════════════"
echo "  NephroPlus RRS  —  http://localhost:$PORT"
echo "    Call Console : http://localhost:$PORT/call.html"
echo "    Dashboard    : http://localhost:$PORT/dashboard.html"
echo "════════════════════════════════════════════════"
echo ""

exec uvicorn api:app --reload --port "$PORT"
