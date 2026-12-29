#!/usr/bin/env bash
# Only system dependencies, no host source tree or model files.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d "$PWD/build/unpack.XXXXXX")
tar xzf "$1" -C "$work"
cd "$work/puli-arm64"
sha256sum -c --quiet SHA256SUMS
exec bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib \
    --symlink usr/lib /lib64 --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$PWD" /app \
    --chdir /app --clearenv --setenv HOME /tmp --setenv PATH /usr/bin --setenv LANG C.UTF-8 \
    /bin/bash -eu -c '
    ./puli --help >/dev/null
    for lib in reference neon bin x2-bin; do
        server=bin/llama-server
        if [[ "$lib" == x2-bin ]]; then server=x2-bin/llama-server; fi
        export LD_LIBRARY_PATH="/app/$lib:/app/$(dirname "$server")"
        ldd "$server" |grep "libggml-cpu.so.1 => /app/$lib/"
        "$server" --version
    done'
