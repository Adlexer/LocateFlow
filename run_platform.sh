#!/usr/bin/env bash
# LocateFlow launcher（WSL）。默认 127.0.0.1:8767；可用 LF_PORT 覆盖。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${LF_PORT:-8767}"
PY="$ROOT/.venv/bin/python"
if [ ! -x "$PY" ]; then
  echo "venv not found: $ROOT/.venv (run bash scripts/setup_env.sh)" >&2
  exit 1
fi
cd "$ROOT"
exec "$PY" -m uvicorn app.api.main:app --host 127.0.0.1 --port "$PORT"