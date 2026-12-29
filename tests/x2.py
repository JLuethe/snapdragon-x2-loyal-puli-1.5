"""Check both the private GGML type and the NEON kernel without loading a model."""
import ctypes as c
from pathlib import Path
import random
import struct
import sys

bin_dir=Path(sys.argv[1])
base=c.CDLL(str(bin_dir/'libggml-base.so'))
cpu=c.CDLL(str(bin_dir/'libggml-cpu.so'))
pack=c.CDLL(str(Path('build/repack.so').resolve())).x2_repack
pack.argtypes=[c.c_char_p,c.c_void_p,c.c_size_t]
validate=base.ggml_validate_row_data
validate.argtypes=[c.c_int,c.c_void_p,c.c_size_t]
validate.restype=c.c_bool
rng=random.Random(145)

def dot(fn,n,w,y):
    val=c.c_float()
    fn(n,c.byref(val),0,w,0,y,0,1)
    return val.value

def check(w,q):
    nb=len(w)//58
    n=nb*256
    dst=c.create_string_buffer(nb*70)
    assert pack(w,dst,nb)==0
    assert validate(145,dst,len(dst))
    for i in range(nb):
        assert dst[70*i+64:70*i+70]==w[58*i+52:58*i+58]
    v0=(c.c_float*n)()
    v1=(c.c_float*n)()
    base.dequantize_row_tq1_g(w,v0,c.c_int64(n))
    base.dequantize_row_q2_x2(dst,v1,c.c_int64(n))
    assert bytes(v0)==bytes(v1), 'dequant mismatch'
    v=memoryview(q).cast('b')
    y=struct.pack('<f256s16h',0.03125,q,*(sum(v[j:j+16]) for j in range(0,256,16)))*nb
    a=dot(cpu.ggml_vec_dot_tq1_g_q8_K,n,w,y)
    b=dot(cpu.ggml_vec_dot_q2_x2_q8_K,n,dst,y)
    assert a==b,(n,a,b)

for i in range(256):
    w=bytearray([i]*48+[0]*4+[i]*4+[i,255-i])
    w[48+i%4]=i
    for q in (bytes(256),bytes([128,127])*128,bytes([127])*256,bytes([128])*256,rng.randbytes(256)):
        check(bytes(w),q)
for n in (4096,6656,19968):
    for _ in range(32):
        check(rng.randbytes(58*(n//256)),rng.randbytes(256))
for j in range(64):
    for p in range(4):
        bad=bytearray(70)
        bad[j]=3<<(2*p)
        assert not validate(145,bytes(bad),70)
print('1376 exact dequant and Q8_K dot pairs, 256 reserved-code rejections')
