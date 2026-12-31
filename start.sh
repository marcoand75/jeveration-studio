#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [ -x "$ROOT/.venv/bin/python" ]; then
  exec "$ROOT/.venv/bin/python" "$ROOT/app_ui.py" "$@"
elif command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT/setup_ui.py" "$@"
else
  echo "Python 3 not found. Run ./setup.sh first." >&2
  exit 1
fi
