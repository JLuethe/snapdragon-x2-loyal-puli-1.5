"""Low-volume checks using one complete row from each Puli TQ1_G tensor."""
import ctypes as c
import math
from pathlib import Path
import random
import struct
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'x2'))
from layout import layout

print('Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 projection replay')
lib=c.CDLL(str(Path(sys.argv[2]).resolve()))
pack=c.CDLL(str(Path('build/repack.so').resolve())).x2_repack
rng=random.Random(145)

def dot(fn,n,w,a):
    result=c.c_float()
    fn(n,c.byref(result),0,w,0,a,0,1)
    return result.value

def q8(data,width):
    out=bytearray()
    for i in range(0,len(data),width):
        group=data[i:i+width]
        scale=max(map(abs,group))/127 or 1.
        q=[round(x/scale) for x in group]
        if width==256:
            out.extend(struct.pack('<f256b16h',scale,*q,*(sum(q[j:j+16]) for j in range(0,256,16))))
        else:
            out.extend(struct.pack('<e32b',scale,*q))
    return bytes(out)

count=weights=0
diff=norm=0
with open(sys.argv[1],'rb') as f:
    base,_,rows=layout(f)
    for off,name,t,dims,_,size in rows:
        if t!=144: continue
        n=dims[0]
        b=n//256
        f.seek(base+off+58*b*rng.randrange(dims[1]))
        w=f.read(58*b)
        assert len(w)==58*b
        dst=c.create_string_buffer(70*b)
        assert pack(w,dst,b)==0
        values=[rng.uniform(-1,1) for _ in range(n)]
        y=q8(values,256)
        ref=dot(lib.ggml_vec_dot_tq1_g_q8_K,n,w,y)
        result=dot(lib.ggml_vec_dot_q2_x2_q8_K,n,dst,y)
        if not math.isfinite(result) or ref!=result: raise ValueError((name,ref,result))
        # Q8_0-style symmetric groups of 32, with FP16 scale. Diagnostic only.
        other=q8(values,32)
        floats=(c.c_float*n)()
        lib.dequantize_row_q2_x2(dst,floats,c.c_int64(n))
        score=0.
        for j,(scale,*q) in enumerate(struct.iter_unpack('<e32b',other)):
            score+=scale*sum(a*x for a,x in zip(q,floats[j*32:j*32+32]))
        diff+=(score-ref)**2
        norm+=ref**2
        weights+=n
        count+=1
        time.sleep(.012)
assert count==312
print(count,'exact full rows,',weights,'weights. Q8_0-style vs Q8_K-style relative L2',math.sqrt(diff/norm))
