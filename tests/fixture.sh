#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
mkdir -p build/day
cc -O2 -c x2/repack.c -o build/day/repack.o
c++ -std=c++17 -O3 -ffp-contract=off -march=armv8.2-a+dotprod -fopenmp tests/fixture.cpp build/day/repack.o -ldl -o build/day/fixture
export LD_LIBRARY_PATH="$d/x2-runtime/build/bin" OMP_WAIT_POLICY=PASSIVE
for mask in 0-17 6-17; do
    cat "$XDG_RUNTIME_DIR/puli-thermal.sample"
    taskset -c "$mask" build/day/fixture "$d/neon/libggml-cpu.so.1" "$d/x2-runtime/build/bin/libggml-cpu.so" > "build/day/fixture-$mask.csv"
    cat "$XDG_RUNTIME_DIR/puli-thermal.sample"
    tail -1 "build/day/fixture-$mask.csv"
done
