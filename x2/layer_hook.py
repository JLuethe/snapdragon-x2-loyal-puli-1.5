"""Optional single-token layer-zero dispatch for the validation executable only."""
from pathlib import Path
import sys
path=Path(sys.argv[1])/'ggml/src/ggml-cpu/ggml-cpu.c'
s=path.read_text()
start=s.index('void ggml_compute_forward_mul_mat(')
anchor='    ggml_barrier(params->threadpool);'
pos=s.index(anchor,start)+len(anchor)
hook="""

    // The test executable supplies a synchronous callback. Normal servers have no hook.
    extern int puli_layer_tile(const char *, const void *, const void *, float *, int, int)
        __attribute__((weak, visibility("default")));
    if (puli_layer_tile && !params->use_ref && src0->type == GGML_TYPE_Q2_X2 &&
        src1->type == GGML_TYPE_F32 && dst->type == GGML_TYPE_F32 &&
        ggml_nrows(src1) == 1 && ggml_is_contiguous(src0) && ggml_is_contiguous(dst) &&
        ne02 == 1 && ne03 == 1 && strncmp(src0->name, "blk.0.", 6) == 0) {
        if (ith == 0 && puli_layer_tile(src0->name, src0->data, params->wdata,
                                       dst->data, ne00, ne01)) {
            atomic_store_explicit(&params->threadpool->current_chunk, 0, memory_order_relaxed);
        }
        ggml_barrier(params->threadpool);
        if (atomic_load_explicit(&params->threadpool->current_chunk, memory_order_relaxed) == 0) {
            ggml_compute_forward_mul_mat_scale(params, dst);
            return;
        }
    }"""
if hook not in s:
    if 'puli_layer_tile' in s: raise ValueError('Unexpected dispatch patch')
    path.write_text(s[:pos]+hook+s[pos:])
