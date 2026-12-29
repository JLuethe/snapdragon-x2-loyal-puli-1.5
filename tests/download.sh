#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export PULI_HOME=$tmp
# Exercise the shipped resumable fetch function with a small local file.
source <(sed '/^u=https:/,$d' scripts/fetch.sh)
printf 'verified bytes for resume' > source
sum=$(sha256sum source | cut -d' ' -f1)
head -c 8 source > valid.part
get valid "file://$tmp/source" "$sum"
cmp source valid
if get bad "file://$tmp/source" "$(printf '0%.0s' {1..64})"; then exit 1; fi
[[ ! -e bad ]]
echo 'Resume and checksum rejection passed'
