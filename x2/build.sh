#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
scripts/fetch.sh source
stage=$(mktemp -d "$d/x2-build.XXXXXX")
echo "$stage"
tar xf "$d/src.tar.gz" -C "$stage" --strip-components=1
(cd "$stage" && git apply "$d/upstream.patch")
scripts/header.sh "$stage"
sed -i 's/Powered by Loyal Puli 1.5 by Loyal/Based on Loyal Puli 1.5 by Loyal, Q2_X2 repack/' "$stage/tools/server/server-http.cpp"
python x2/install.py "$stage"
python x2/dispatch.py "$stage"
python x2/layer_hook.py "$stage"
scripts/request-errors.sh "$stage"
cmake -S "$stage" -B "$stage/build" -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_BUILD_EXAMPLES=OFF
cmake --build "$stage/build" -j1 --target ggml-cpu
mkdir -p build
cc -O2 -shared -fPIC x2/repack.c -o build/repack.so
python tests/x2.py "$stage/build/bin"
cmake --build "$stage/build" -j1 --target llama-server
echo "Built $stage/build/bin"
tests/graph.sh "$stage"
ln -sfnT "$stage" "$d/x2-runtime"
