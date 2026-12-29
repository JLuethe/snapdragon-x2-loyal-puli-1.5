#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=${PULI_HOME:-$HOME/local-ai/puli-x2}
l=$d/llama.cpp-b13449
cpu=$l/ggml/src/ggml-cpu
mkdir -p "$d/reference"
if [[ ! -f "$cpu/arch/arm/quants.c.orig" ]]; then
    cp -a "$l/build/bin"/libggml-cpu.so* "$d/reference/"
    cp "$cpu/arch/arm/quants.c" "$cpu/arch/arm/quants.c.orig"
    sed -i '81,86{/^#define ggml_vec_dot_tq1_g_q8_K_generic/d;}' "$cpu/arch-fallback.h"
fi
if [[ ! -f "$cpu/ops.cpp.orig" ]]; then cp "$cpu/ops.cpp" "$cpu/ops.cpp.orig"; fi
cp "$cpu/ops.cpp.orig" "$cpu/ops.cpp"
cat "$cpu/arch/arm/quants.c.orig" kernels/tq1g.c > "$cpu/arch/arm/quants.c"
cmake --build "$l/build" -j"${JOBS:-12}" --target ggml-cpu
mkdir -p "$d/neon"
cp -a "$l/build/bin"/libggml-cpu.so* "$d/neon/"
python - "$cpu/ops.cpp" <<'PY'
from pathlib import Path
import sys
ops = Path(sys.argv[1])
src = ops.read_text()
idx = src.index('        for (int64_t j = 0; j < n; j++) {\n            dst_row[j] = ggml_fwht_load')
ops.write_text('#include <arm_neon.h>\n'+src[:idx]+Path('kernels/fwht.inc').read_text()+src[idx:])
PY
cmake --build "$l/build" -j"${JOBS:-12}" --target ggml-cpu
python tests/dot.py "$l/build/bin/libggml-cpu.so"
"$l/build/bin/test-quantize-fns"
