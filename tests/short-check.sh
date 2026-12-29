#!/usr/bin/env bash
# One low-thread-count correctness run, never llama-bench.
set -euo pipefail
cd "$(dirname "$0")/.."
mode=$1
group=${2:-smoke}
case "$group" in
    smoke) prompts=('The capital of Australia is');;
    mixed) prompts=('12 + 15 =' 'def add(a, b): return' 'The river flows' 'Bonjour, café ☕');;
    serial) prompts=('The capital of Australia is'); export PULI_SEQUENTIAL=1;;
    *) exit 2;;
esac
mkdir -p build/day
start=$(date +%s)
out=build/day/$group-$mode
python tests/guard.py tests/completion.sh "$mode" 4 "${prompts[@]}" >"$out.bin" 2>"$out.log" || {
    tail -14 "$out.log" >&2; exit 1;
}
grep -aE '^(Before|After|load_ms=|sample=)' "$out.log"
test "$(stat -c %s "$out.bin")" -eq $((202048*4*4*${#prompts[@]}))
journalctl -b -k --since "@$start" --no-pager -p warning -o cat >"$out.kernel"
if grep -Ei 'pcie|aer:|nvme|dpu error|oom|hung task|BTRFS|watchdog' "$out.kernel"; then
    echo "New kernel warning, stopping" >&2; exit 1
fi
baseline=reference
if [[ "$group" == mixed ]]; then baseline=neon; fi
if [[ $mode != "$baseline" && $group != serial ]]; then
    cmp "build/day/$group-$baseline.bin" "$out.bin"
    echo "$mode logits exactly match $baseline"
fi
