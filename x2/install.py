"""Apply the private Q2_X2 type to a fresh b13449 tree with Loyal's patch."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
here=Path(__file__).parent

def edit(path,old,new):
    f=root/path
    s=f.read_text()
    if s.count(old)!=1:
        raise ValueError(f'Unexpected source in {path}: {old}')
    f.write_text(s.replace(old,new))

def before(path,anchor,text):
    edit(path,anchor,text+anchor)

edit('ggml/include/ggml.h','GGML_TYPE_COUNT   = 145,','GGML_TYPE_Q2_X2 = 145,\n        GGML_TYPE_COUNT = 146,')
before('include/llama.h','        LLAMA_FTYPE_MOSTLY_TQ1_G','        LLAMA_FTYPE_MOSTLY_Q2_X2 = 145,\n')
before('src/llama-model-loader.cpp','        case LLAMA_FTYPE_MOSTLY_TQ1_G:',
       '        case LLAMA_FTYPE_MOSTLY_Q2_X2: name = "Q2_X2 experimental"; break;\n')
before('src/llama-model-loader.cpp','            case GGML_TYPE_TQ1_G:',
       '            case GGML_TYPE_Q2_X2: ftype = LLAMA_FTYPE_MOSTLY_Q2_X2; break;\n')
before('ggml/src/ggml-quants.h','GGML_API void dequantize_row_tq1_g(',
       'GGML_API void dequantize_row_q2_x2(const void *, float *, int64_t);\n')
before('ggml/src/ggml-quants.c','void dequantize_row_tq1_g(','''void dequantize_row_q2_x2(const void *src, float *out, int64_t k) {
    const uint8_t *x=src;
    GGML_ASSERT(k%256==0);
    for (int64_t i=0;i<k;i+=256,x+=70) {
        for (int j=0;j<256;j++) {
            int trit=((x[j%64]>>(2*(j/64)))&3)-1;
            int gain=(x[64+j/64]>>(2*((j/16)%4)))&3;
            out[i+j]=(tq1_g_gain[gain]*tq1_g_scale(x[68+j/128]))*trit;
        }
    }
}

''')
before('ggml/src/ggml-quants.c','        case GGML_TYPE_TQ1_G:', '''        case GGML_TYPE_Q2_X2:
            for (size_t i=0;i<nb;i++) {
                const uint8_t *p=(const uint8_t *)data+70*i;
                for (int j=0;j<64;j++) if ((p[j] & (p[j]>>1)) & 0x55) return false;
            }
            break;
''')
before('ggml/src/ggml.c','    [GGML_TYPE_TQ1_G] = {','''    [GGML_TYPE_Q2_X2] = {
        .type_name = "q2_x2", .blck_size = 256, .type_size = 70, .is_quantized = true,
        .to_float = (ggml_to_float_t)dequantize_row_q2_x2,
    },
''')
before('ggml/src/ggml-cpu/quants.h','void ggml_vec_dot_tq1_g_q8_K(',
       'void ggml_vec_dot_q2_x2_q8_K(int,float *,size_t,const void *,size_t,const void *,size_t,int);\n')
before('ggml/src/ggml-cpu/ggml-cpu.c','    [GGML_TYPE_TQ1_G] = {','''    [GGML_TYPE_Q2_X2] = {
        .vec_dot = ggml_vec_dot_q2_x2_q8_K, .vec_dot_type = GGML_TYPE_Q8_K, .nrows = 1,
    },
''')
path='ggml/src/ggml-cpu/arch/arm/quants.c'
with (root/path).open('a') as out:
    out.write((here/'neon.c').read_text())
