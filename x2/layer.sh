#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
bin=$d/x2-runtime/build/bin
out=$PWD/build/x2hex
sdk=${HEXAGON_SDK_ROOT:-$HOME/Code/qvac-a16/hexagon-sdk}
tools=${HEXAGON_TOOLS_ROOT:-$sdk/tools/HEXAGON_Tools/21.0.04}/Tools
rpc=${FASTRPC_ROOT:-$HOME/local-ai/qwen4-cpu/accel-research/fastrpc-src}
cc -O2 -march=armv8.2-a+dotprod -include stdint.h -Duint8=uint8_t -Dint32=int32_t -Duint32=uint32_t -I"$rpc/inc" -I"$out" -I"$sdk/incs" -I"$sdk/incs/stddef" -shared -fPIC x2/layer.c "$out/pulidsp_stub.c" -L"$rpc/src/.libs" -lcdsprpc -L"$bin" -lggml-cpu -lggml-base -lm -o "$out/layer.so"
export LD_LIBRARY_PATH="$bin:$rpc/src/.libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export ADSP_LIBRARY_PATH="$out;$tools/target/hexagon/lib/v81/G0/pic;${ADSP_LIBRARY_PATH:-}"
mkdir -p build/day
c++ -Wno-deprecated-declarations -O1 -std=c++17 -I"$d/x2-runtime/include" -I"$d/x2-runtime/ggml/include" tests/completion.cpp -L"$bin" -lllama -lggml-base -o "$out/check"
for mode in cpu fallback dsp; do
    dir=$PWD/build/day/layer-$mode
    mkdir -p "$dir"
    rm -f "$dir"/*.f32 "$dir"/*.f32.cold
    opts=()
    if [[ $mode != cpu ]]; then opts+=("LD_PRELOAD=$out/layer.so"); fi
    if [[ $mode == fallback ]]; then opts+=(PULI_FAIL_TILE=1); fi
    timeout 50 env PULI_LAYER=1 PULI_TRACE="$dir" "${opts[@]}" "$out/check" "${PULI_X2_FILE:-$d/Loyal-Puli-1.5-30B-Q2_X2.gguf}" 3 Hello >"$dir/logits.bin" 2>"$dir/log"
    grep -E '^(layer |resident |sample=)' "$dir/log"
    test -s "$dir/layer.f32"
    test "$(find "$dir" -name 'blk*.weight.f32' | wc -l)" = 6
    test "$(find "$dir" -name '*.f32.cold' | wc -l)" = 13
    test "$(find "$dir" -name '*.f32' | wc -l)" = 13
    if [[ $mode != cpu ]]; then
        grep -qx 'layer close=0' "$dir/log"
        for file in build/day/layer-cpu/{*.f32,*.f32.cold,logits.bin}; do cmp "$file" "$dir/${file##*/}"; done
    fi
done
grep -q '^layer fallback' build/day/layer-fallback/log
test "$(grep -c '^layer blk' build/day/layer-dsp/log)" = 12
awk '/^resident / {
    split($3,w,"="); split($4,c,"="); n++
    if(n<=6){sent+=w[2]}else{repeat+=w[2]; calls+=c[2]}
} END {exit !(n==12 && sent==131389440 && repeat==0 && calls==32)}' build/day/layer-dsp/log
echo 'Layer, six matrices and logits matched for DSP and CPU fallback'
