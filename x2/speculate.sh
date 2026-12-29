#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
x=$d/x2-runtime
mkdir -p build/day
c++ -std=c++17 -Wno-deprecated-declarations -O1 -I"$x/include" -I"$x/ggml/include" x2/speculate.cpp \
    -L"$x/build/bin" -lllama -lggml-base -o build/day/speculate
export LD_LIBRARY_PATH="$x/build/bin"
exec build/day/speculate "${PULI_X2_FILE:-$d/Loyal-Puli-1.5-30B-Q2_X2.gguf}" "$@"
