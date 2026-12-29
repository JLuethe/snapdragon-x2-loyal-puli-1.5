#!/usr/bin/env bash
set -euo pipefail
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
name=Glimmer-1.5-30B-DFlash2-309MiB-stock-IQ2_XXS.gguf
rev=2c43050fa929b31c90efe135c609b8e77d2720ef
url=https://huggingface.co/realmistaking/Muse-Glimmer-1.5-30B-DFlash2-CompactVRAM-309MiB-563MiB-GGUF/resolve
hash=28eed3b3b9aa6634a762d316158870654ed02ee43c1dc1c956940e5ea8f56a53
cd "$d"
if [[ ! -f $name ]]; then
    curl -fsSL --retry 2 --limit-rate 10M -C - "$url/$rev/$name" -o "$name.part"
    echo "$hash  $name.part" | sha256sum -c -
    mv "$name.part" "$name"
else
    echo "$hash  $name" | sha256sum -c -
fi
