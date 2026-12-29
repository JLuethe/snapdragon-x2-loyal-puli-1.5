#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
l=$d/llama.cpp-b13449
[[ $(uname -m) == aarch64 ]] && grep -qw asimddp /proc/cpuinfo || { echo 'Requires ARM64 Linux with dot product'; exit 1; }
scripts/fetch.sh source
exec 8>"$d/.build.lock"
flock 8
if [[ ! -f $l/.puli-patched ]]; then
    stage=$(mktemp -d "$d/src.XXXXXX")
    tar -xf "$d/src.tar.gz" -C "$stage" --strip-components=1
    (cd "$stage"; git apply "$d/upstream.patch")
    scripts/header.sh "$stage"
    touch "$stage/.puli-patched"
    mv -T "$stage" "$l"
fi
scripts/request-errors.sh "$l"
cmake -S "$l" -B "$l/build" -DGGML_NATIVE=ON -DLLAMA_BUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$l/build" -j"${JOBS:-12}" --target llama-bench llama-server test-quantize-fns
scripts/optimize.sh
scripts/fetch.sh
