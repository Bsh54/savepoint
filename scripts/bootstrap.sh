#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

uv venv -q .venv
. .venv/bin/activate
uv pip install -q -e ".[dev]"
pytest -q

if command -v npm >/dev/null; then
  (cd bots && npm install --silent)
fi

echo "ready. copy .env.example to .env and fill it in."
