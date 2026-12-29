#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
for mode in neon fused x2; do
    dir=build/day/trace-$mode
    mkdir -p "$dir"
    PULI_TRACE=$dir python tests/guard.py tests/completion.sh "$mode" 1 'Hello' >"$dir/logits.bin" 2>"$dir/trace.log" || { tail "$dir/trace.log"; exit 1; }
    for item in input scaled rotated projection output; do
        test -s "$dir/$item.f32"
        cmp "build/day/trace-neon/$item.f32" "$dir/$item.f32"
    done
    cmp build/day/trace-neon/logits.bin "$dir/logits.bin"
    echo "$mode matched all five stages and logits"
done
