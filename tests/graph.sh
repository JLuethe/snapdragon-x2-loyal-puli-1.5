#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
g=$1
shift
cc -O1 -c x2/repack.c -o build/repack.o
c++ -std=c++17 -O1 -I"$g/ggml/include" tests/graph.cpp build/repack.o -L"$g/build/bin" -Wl,-rpath,"$g/build/bin" -lggml-cpu -lggml-base -o build/graph
OMP_NUM_THREADS=1 build/graph "$@"
