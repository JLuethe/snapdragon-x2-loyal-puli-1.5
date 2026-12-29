#!/usr/bin/env bash
# Local candidate, weights excluded.
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
src="$d/llama.cpp-b13449"
mkdir -p build
stage=$(mktemp -d "$PWD/build/pkg.XXXXXXXX")
pkg=$stage/puli-arm64
mkdir -p "$pkg"/{bin,x2-bin,neon,reference,licenses,scripts}
cp puli LICENSE README.md X2.md VALIDATION.md OVERNIGHT.md "$pkg/"
mkdir -p "$pkg/assets"
cp assets/{Trit-and-Spark,Trit,Spark}.png "$pkg/assets/"
cp scripts/fetch.sh "$pkg/scripts/"
for name in bin x2-bin; do
    bin=$src/build/bin
    if [[ $name == x2-bin ]]; then bin=$d/x2-runtime/build/bin; fi
    cp -L "$bin"/{llama-server,libllama-server-impl.so,libggml.so.1,libggml-base.so.1,libggml-cpu.so.1,libllama-common.so.1,libllama.so.1,libmtmd.so.1} "$pkg/$name/"
done
for name in reference neon; do
    cp -L "$d/$name/libggml-cpu.so.1" "$pkg/$name/"
done
for file in "$pkg"/{reference,neon,bin,x2-bin}/*; do
    old=$(readelf -d "$file" | sed -n 's/.*(RUNPATH).*\[\(.*\)\]/\1/p')
    if [[ -n $old ]]; then
        cmake -DFILE="$file" -DOLD="$old" -P scripts/relocate.cmake
    fi
done
cp "$src/LICENSE" "$pkg/licenses/llama.cpp"
cp "$src"/licenses/* "$pkg/licenses/"
for f in "$src"/vendor/{cpp-httplib,wuffs,hash/*}/LICENSE*; do
    cp "$f" "$pkg/licenses/$(basename "$(dirname "$f")")"
done
head -35 "$src/vendor/sheredom/subprocess.h" > "$pkg/licenses/subprocess"
tail -50 "$src/vendor/miniaudio/miniaudio.h" > "$pkg/licenses/miniaudio"
url=https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/resolve/1942c4667ec1ac4ba2c64513739f3b99390ab983
for f in LICENSE LICENSE-NAL.txt USAGE_POLICY.md; do
    curl -fsSL --retry 2 "$url/$f" -o "$pkg/licenses/$f"
done
cat > "$pkg/NOTICE" <<'EOF2'
Community ARM64 Linux test package for Snapdragon X2 Elite. Requires Python 3.11+,
Bash, curl, flock, sha256sum and compatible Linux runtime libraries, including
OpenSSL 4, libgomp and libstdc++. The binaries use native A16 instructions.

Original code MIT. Modified llama.cpp b13449 using LoyalAI's Puli patch and local
NEON, FWHT, attribution and Q2_X2 changes. See licenses/ and the project source
https://github.com/JLuethe/snapdragon-x2-loyal-puli-1.5

Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai).
The optional Q2_X2 representation is based on Loyal Puli 1.5 by Loyal with
four two-bit planes per block. Weights and SDK files are excluded.
Use ./puli --help for options. Default weights download separately.
EOF2
(cd "$pkg"; find . -type f ! -name SHA256SUMS -print0 |sort -z |xargs -0 sha256sum > SHA256SUMS)
tar -C "$stage" -cf - puli-arm64 | gzip -1 > "$stage/puli-arm64.tar.gz"
(cd "$stage"; sha256sum puli-arm64.tar.gz > SHA256SUMS)
echo "$stage"
