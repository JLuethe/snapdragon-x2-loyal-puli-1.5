#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
rpc=${FASTRPC_ROOT:-$HOME/local-ai/qwen4-cpu/accel-research/fastrpc-src}
mkdir -p build/day
cc -Wall -O1 -I"$rpc/inc" tests/mapped.c -L"$rpc/src/.libs" -lcdsprpc -o build/day/mapped
LD_LIBRARY_PATH="$rpc/src/.libs" build/day/mapped
