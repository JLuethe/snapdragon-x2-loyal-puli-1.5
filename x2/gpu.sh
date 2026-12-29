#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
lab=${OPENCL_LAB:-../snapdragon-x2-opencl-lab}
cc -O1 -Ibuild -I"$lab/.lab/root/usr/include" x2/adreno.c -lOpenCL -o build/adreno
if [[ -x "$lab/rusticl" ]]; then
    exec timeout 15 "$lab/rusticl" "$PWD/build/adreno" "$@"
fi
exec timeout 15 build/adreno "$@"
