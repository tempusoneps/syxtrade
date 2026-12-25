#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  exec "$ROOT_DIR/.venv/bin/python" "$ROOT_DIR/run.py" "$@"
elif command -v uv >/dev/null 2>&1; then
  exec uv run python "$ROOT_DIR/run.py" "$@"
else
  exec python3 "$ROOT_DIR/run.py" "$@"
fi
