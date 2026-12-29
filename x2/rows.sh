#!/usr/bin/env bash
# After tests/trace.sh, x2/fixtures.py and x2/hex.sh device.
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
bin=$d/x2-runtime/build/bin
out=$PWD/build/x2hex
sdk=${HEXAGON_SDK_ROOT:-$HOME/Code/qvac-a16/hexagon-sdk}
tools=${HEXAGON_TOOLS_ROOT:-$sdk/tools/HEXAGON_Tools/21.0.04}/Tools
rpc=${FASTRPC_ROOT:-$HOME/local-ai/qwen4-cpu/accel-research/fastrpc-src}
python x2/row_fixture.py "$d/Loyal-Puli-1.5-30B-Q2_X2.gguf" "$bin/libggml-cpu.so"
cc -O2 -march=armv8.2-a+dotprod -include stdint.h -Duint8=uint8_t -Dint32=int32_t -Duint32=uint32_t -I"$rpc/inc" -I"$out" -I"$sdk/incs" -I"$sdk/incs/stddef" x2/rows.c "$out/pulidsp_stub.c" -L"$rpc/src/.libs" -lcdsprpc -L"$bin" -lggml-cpu -lggml-base -lm -o "$out/rows"
export LD_LIBRARY_PATH="$bin:$rpc/src/.libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export ADSP_LIBRARY_PATH="$out;$tools/target/hexagon/lib/v81/G0/pic;${ADSP_LIBRARY_PATH:-}"
timeout 15 "$out/rows"
