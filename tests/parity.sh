#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
l=$d/llama.cpp-b13449
bin=$l/build/bin
mkdir -p build
c++ -O2 -std=c++17 -I"$l/include" -I"$l/ggml/include" tests/logits.cpp -L"$bin" -lllama -o build/logits
for mode in reference neon fused; do
    LD_LIBRARY_PATH="$d/$mode:$bin" build/logits "$d/model.gguf" "${1:-The capital of Australia is}" >"build/$mode.bin" 2>"build/$mode.log"
    cmp build/reference.bin "build/$mode.bin"
    echo "$mode matched $(stat -c %s build/$mode.bin) bytes"
done
