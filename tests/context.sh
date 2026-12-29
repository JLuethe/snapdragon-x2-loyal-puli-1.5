#!/usr/bin/env bash
# Compare short identical prompts at several configured capacities.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/day
unset PULI_TEST_Q8 PULI_SEQUENTIAL
for capacity in 512 2048 4096 8192 q8; do
    export PULI_TEST_CTX=$capacity
    if [[ $capacity == q8 ]]; then export PULI_TEST_CTX=512 PULI_TEST_Q8=1; fi
    out=build/day/context-$capacity
    python tests/guard.py tests/completion.sh x2 2 'Hello' >"$out.bin" 2>"$out.log"
    grep -E 'KV buffer size|first_ms|total_ms|sample=|faults|After' "$out.log"
    if [[ $capacity != q8 ]]; then cmp build/day/context-512.bin "$out.bin"; fi
done
python - <<'PY'
from array import array
from pathlib import Path
from math import sqrt
def logits(mode):
    data=array('f',Path(f'build/day/context-{mode}.bin').read_bytes())
    assert len(data)==2*202048
    return data
a,b=logits('512'),logits('q8')
for i in range(0,len(a),202048):
    x,y=a[i:i+202048],b[i:i+202048]
    assert x.index(max(x))==y.index(max(y))
    print('Q8 KV step',i//202048,'relative L2',sqrt(sum((p-q)**2 for p,q in zip(x,y))/sum(p*p for p in x)))
PY
