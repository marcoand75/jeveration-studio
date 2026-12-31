#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="$(tr -d '[:space:]' < VERSION)"
STAGE="$ROOT/dist/_linux_stage/Jeveration-Studio"
OUT_TGZ="$ROOT/dist/Jeveration-Studio-${VERSION}-linux.tar.gz"

echo "=== Building Linux portable archive v${VERSION} ==="
rm -rf "$ROOT/dist/_linux_stage" "$OUT_TGZ"
mkdir -p "$STAGE"

cp -f api.py app_ui.py setup_ui.py setup.sh start.sh generate.py dense_predict.py image_to_image.py \
      requirements.txt studio.toml VERSION README.md README.it.md CHANGELOG.md CONTRIBUTING.md \
      CODE_OF_CONDUCT.md SECURITY.md LICENSE.md THIRD_PARTY_LICENSES.md NOTICE \
      "$STAGE/"
cp -f packaging/linux/jeveration-studio.desktop "$STAGE/"
chmod +x "$STAGE/setup.sh" "$STAGE/start.sh"

for d in ui jeveration examples tools gguf_src docs; do
  mkdir -p "$STAGE/$d"
  tar -cf - --exclude='__pycache__' --exclude='*.pyc' --exclude='*.exe' --exclude='*.dll' --exclude='ggml' --exclude='site' "$d" | tar -xf - -C "$STAGE"
done

tar -czf "$OUT_TGZ" -C "$ROOT/dist/_linux_stage" "Jeveration-Studio"
rm -rf "$ROOT/dist/_linux_stage"

(cd "$ROOT/dist" && sha256sum "$(basename "$OUT_TGZ")" >> SHA256SUMS.txt)
echo "Built: $OUT_TGZ"
