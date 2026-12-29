#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
g="$d/llama.cpp-b13449"
mkdir -p build
c++ -std=c++17 -O0 -I"$g/common" -I"$g/vendor" -I"$g/include" -I"$g/ggml/include" tests/template.cpp -L"$g/build/bin" -Wl,-rpath,"$g/build/bin" -lllama-common -lggml-base -o build/template
OMP_NUM_THREADS=1 build/template "$d/model.gguf"
