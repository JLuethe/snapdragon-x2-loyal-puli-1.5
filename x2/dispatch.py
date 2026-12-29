"""Add read-only Q2_X2 row decoding and explicit unsupported clamp handling."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'ggml/src/ggml-cpu/ops.cpp'
src=p.read_text()
for op in ('get_rows','clamp'):
    start=src.index('void ggml_compute_forward_'+op+'(')
    idx=src.index('        case GGML_TYPE_TQ1_G:',start)
    if idx>src.index('\n}',start): raise ValueError(op)
    src=src[:idx]+'        case GGML_TYPE_Q2_X2:\n'+src[idx:]
p.write_text(src)
