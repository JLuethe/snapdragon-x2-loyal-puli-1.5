#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
mode=$1
shift
g="$d/llama.cpp-b13449"
model="$d/model.gguf"
case "$mode" in
reference|neon|fused) ;;
x2) g="$d/x2-runtime"; model="${PULI_X2_FILE:-$d/Loyal-Puli-1.5-30B-Q2_X2.gguf}";;
*) exit 2;;
esac
bin=$g/build/bin
mkdir -p build/day
exe=build/day/completion-$mode
c++ -std=c++17 -O1 -Wno-deprecated-declarations -I"$g/include" -I"$g/ggml/include" tests/completion.cpp -L"$bin" -lllama -lggml-base -o "$exe"
export LD_LIBRARY_PATH="$bin"
if [[ $mode == reference || $mode == neon ]]; then
    test -e "$d/$mode/libggml-cpu.so.1"
    export LD_LIBRARY_PATH="$d/$mode:$bin"
fi
exec "$exe" "$model" "$@"
