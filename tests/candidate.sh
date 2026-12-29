#!/usr/bin/env bash
# Expect the release directory and a prior tests/short-check.sh neon trace.
set -euo pipefail
cd "$(dirname "$0")/.."
export PULI_X2_FILE="$1/Loyal-Puli-1.5-30B-Q2_X2.gguf"
mkdir -p build/day
python tests/guard.py python x2/verify_release.py "$1"
python tests/guard.py tests/completion.sh x2 4 'The capital of Australia is' \
    >build/day/candidate.bin 2>build/day/candidate.log
grep -E 'general.name|sample=|After' build/day/candidate.log
cmp build/day/smoke-neon.bin build/day/candidate.bin
echo 'Candidate logits match original NEON'
