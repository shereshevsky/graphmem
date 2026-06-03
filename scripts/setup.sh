#!/usr/bin/env bash
# graphmem one-shot setup. Idempotent.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> Checking Python >= 3.10"
python3 -c 'import sys; assert sys.version_info >= (3,10), f"have {sys.version}"' \
  || { echo "Python 3.10+ required" >&2; exit 1; }

echo "==> Creating venv (.venv)"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

echo "==> Installing graphmem + dependencies"
pip install -U pip
pip install -e .

echo "==> Copying .env if missing"
if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "    wrote .env (edit to taste)"
fi

echo "==> Checking Ollama"
OLLAMA_HOST="${OLLAMA_HOST:-http://localhost:11434}"
if ! curl -sf "$OLLAMA_HOST/api/tags" >/dev/null 2>&1; then
  echo "    Ollama not reachable at $OLLAMA_HOST" >&2
  echo "    Install: https://ollama.com/download" >&2
  echo "    Then re-run: make models" >&2
  exit 1
fi
echo "    Ollama OK"

echo "==> Pulling embedding model (bge-m3)"
ollama pull bge-m3

cat <<'NEXT'

==> Setup complete.

Next steps:
  1. Pull an LLM. The recommended one is large:
        ollama pull qwen2.5:32b-instruct-q4_K_M     # 24 GB VRAM-class
     Smaller fallback (lower extraction quality):
        ollama pull qwen2.5:7b-instruct

  2. (optional) Edit .env to point LLM_MODEL at the model you pulled.

  3. Start the server:
        make serve

  4. In another shell, smoke-test:
        make test

  5. Wire into pi:
        make install-pi-skill        # copies SKILL.md + symlinks `notes` CLI

NEXT
