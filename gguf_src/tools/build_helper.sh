#!/usr/bin/env bash
# Build llama.cpp shared libs + jev-backbone helper on Linux/WSL.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC="$ROOT/third_party/llama.cpp"
BUILD="$SRC/build"

if [ ! -d "$SRC" ]; then
  mkdir -p "$ROOT/third_party"
  git clone https://github.com/ggml-org/llama.cpp "$SRC"
  git -C "$SRC" checkout 918fe468dbaae80bcdaf975c1b368023f2578ead
fi

CUDA_FLAG=""
if command -v nvcc >/dev/null 2>&1; then
  CUDA_FLAG="-DGGML_CUDA=ON"
fi

cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
  -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_SERVER=OFF $CUDA_FLAG
cmake --build "$BUILD" -j"$(nproc)" --target llama llama-quantize

g++ -O2 -std=c++17 -I"$SRC/include" -I"$SRC/ggml/include" \
  "$ROOT/gguf_src/tools/jev_backbone.cpp" \
  -L"$BUILD/bin" -L"$BUILD/src" -L"$BUILD/ggml/src" \
  -Wl,-rpath,'$ORIGIN' -lllama -lggml -lggml-base \
  -o "$ROOT/gguf_src/tools/jev-backbone"

cp -f "$BUILD"/bin/lib*.so* "$ROOT/gguf_src/tools/" 2>/dev/null || true
echo "built $ROOT/gguf_src/tools/jev-backbone"
