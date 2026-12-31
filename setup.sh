#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

SKIP_DOWNLOAD=0
SKIP_BUILD=0
WITH_BACKBONE=1

for arg in "$@"; do
  case "$arg" in
    --skip-download) SKIP_DOWNLOAD=1 ;;
    --skip-build) SKIP_BUILD=1 ;;
    --no-backbone) WITH_BACKBONE=0 ;;
  esac
done

echo "=== Jeveration Studio Setup (Linux/macOS) ==="

PY_BIN=""
for cand in python3.12 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    if "$cand" -c "import sys; assert sys.version_info >= (3,12)" >/dev/null 2>&1; then
      PY_BIN="$cand"
      break
    fi
  fi
done
if [ -z "$PY_BIN" ]; then
  echo "ERROR: Python 3.12+ is required." >&2
  exit 1
fi

VENV_PY="$ROOT/.venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  echo "[1/4] Creating .venv..."
  "$PY_BIN" -m venv "$ROOT/.venv"
else
  echo "[1/4] .venv already exists."
fi

echo "[2/4] Upgrading pip & installing dependencies..."
"$VENV_PY" -m pip install --upgrade pip
"$VENV_PY" -m pip install torch torchvision
"$VENV_PY" -m pip install -r "$ROOT/requirements.txt"

if [ "$SKIP_DOWNLOAD" -eq 0 ]; then
  echo "[3/4] Downloading models..."
  WB="True"
  [ "$WITH_BACKBONE" -eq 0 ] && WB="False"
  "$VENV_PY" -c "from ui.setup_checks import _download_models; import sys; sys.exit(_download_models(with_backbone=$WB, on_log=lambda s: print(s, end='')))"
else
  echo "[3/4] Skipping model download."
fi

if [ "$SKIP_BUILD" -eq 0 ]; then
  echo "[4/4] Building llama.cpp + jev-backbone..."
  bash "$ROOT/gguf_src/tools/build_helper.sh"
else
  echo "[4/4] Skipping build."
fi

echo ""
"$VENV_PY" "$ROOT/setup_ui.py" --check || true
echo "Run ./start.sh to start Jeveration Studio."
