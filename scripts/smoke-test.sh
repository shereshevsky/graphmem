#!/usr/bin/env bash
# End-to-end smoke test: boot server, ingest tiny corpus, query, tear down.
# Uses a smaller LLM by default so this finishes in minutes, not hours.
# Quality of extraction on a 7B model is poor (LightRAG Issue #30); this
# only verifies the pipeline plumbing, not retrieval quality.
set -euo pipefail

cd "$(dirname "$0")/.."

# shellcheck disable=SC1091
source .venv/bin/activate

export LLM_MODEL="${SMOKE_LLM_MODEL:-qwen2.5:7b-instruct}"
export WORKSPACE="smoketest_$$"
export WORKING_DIR="${PWD}/data/smoke"
export SERVER_PORT="${SMOKE_PORT:-9623}"

# Clean previous smoke artifacts.
rm -rf "$WORKING_DIR"
mkdir -p "$WORKING_DIR"

echo "==> Smoke config: LLM=$LLM_MODEL WORKSPACE=$WORKSPACE PORT=$SERVER_PORT"
echo "==> Starting server in background"
uvicorn graphmem.server:app --host 127.0.0.1 --port "$SERVER_PORT" > "$WORKING_DIR/server.log" 2>&1 &
PID=$!
cleanup() {
  echo "==> Tearing down (server pid=$PID)"
  kill "$PID" 2>/dev/null || true
  wait "$PID" 2>/dev/null || true
  rm -rf "$WORKING_DIR"
}
trap cleanup EXIT

# Wait for /health
echo -n "==> Waiting for server "
for i in $(seq 1 60); do
  if curl -sf "http://127.0.0.1:${SERVER_PORT}/health" >/dev/null 2>&1; then
    echo "(ready in ${i}s)"; break
  fi
  echo -n "."
  sleep 1
  if [[ $i -eq 60 ]]; then
    echo
    echo "FAIL: server didn't come up. Tail of server.log:" >&2
    tail -50 "$WORKING_DIR/server.log" >&2 || true
    exit 1
  fi
done

export GRAPHMEM_URL="http://127.0.0.1:${SERVER_PORT}"

echo "==> Ingesting examples/tiny-corpus.md (this calls the LLM; can take 1-5 min)"
./cli/notes ingest examples/tiny-corpus.md

echo "==> Querying (mix mode)"
out=$(./cli/notes query "What does the project graphmem do, and on what port does it run?")
echo "----- answer -----"
echo "$out"
echo "------------------"

if [[ -z "$out" ]]; then
  echo "FAIL: empty answer" >&2
  exit 1
fi

# Heuristic: answer should mention "graphmem" or the port number.
if ! echo "$out" | grep -qiE 'graphmem|962[0-9]'; then
  echo "WARN: answer didn't mention 'graphmem' or a 962x port. Extraction may be weak."
  echo "      This is expected on small LLMs (see LightRAG Issue #30)."
fi

echo "==> Smoke test passed (pipeline plumbing OK)"
