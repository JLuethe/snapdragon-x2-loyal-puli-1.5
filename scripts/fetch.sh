#!/usr/bin/env bash
set -euo pipefail
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
mkdir -p "$d"
cd "$d"
exec 9>.fetch.lock
flock 9
get() {
    local file=$1 url=$2 hash=$3
    if [[ -f $file ]]; then
        echo "$hash  $file" | sha256sum -c -
        return $?
    fi
    if [[ -f $file.part ]] && echo "$hash  $file.part" | sha256sum --status -c -; then
        mv "$file.part" "$file"
        return $?
    fi
    curl -fL --speed-limit 2048 --speed-time 25 --retry 4 -C - "$url" -o "$file.part" || return 1
    if ! echo "$hash  $file.part" | sha256sum -c -; then
        mv "$file.part" "$file.rejected.$BASHPID"
        return 1
    fi
    mv "$file.part" "$file"
}
u=https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/resolve/1942c4667ec1ac4ba2c64513739f3b99390ab983
if [[ ${1:-} == source ]]; then
    get src.tar.gz https://codeload.github.com/ggml-org/llama.cpp/tar.gz/refs/tags/b13449 79a721924583ac0fd0461adcf34027b2fa2103f435537810db63dfba001b2c0d
    get upstream.patch "$u/llama.cpp-puli-tq1g.patch" 8768645b4a25667ac82f68e6b48031b299b0d65d005cde20ad3adad21164d265
else
    get model.gguf "$u/Loyal-Puli-1.5-30B-TQ1_G.gguf" e6005c21f57c8383d57fb9cb3c44c972dde7b3c69545af1fd8d9f3ce4c52182c
fi
