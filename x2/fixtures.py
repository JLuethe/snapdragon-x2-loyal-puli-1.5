"""Sample one block from each ternary tensor for accelerator replay."""
import ctypes as c
import random
import struct
import sys
import time
from pathlib import Path
from layout import layout

print('Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 replay')
rng=random.Random(145)
lib=c.CDLL(str(Path('build/repack.so').resolve()))
cpu=c.CDLL(str(Path(sys.argv[2]).resolve()))
scale=(c.c_float*256).in_dll(cpu,'tq1_g_scale_cpu')
gain=(c.c_float*4).in_dll(cpu,'tq1_g_gain_cpu')
fma=c.CDLL('libm.so.6').fmaf
fma.argtypes=[c.c_float]*3
fma.restype=c.c_float
def f32(x): return c.c_float(x).value
records=bytearray()
expected=[]
scores=[]
layers=set()
widths=set()
with open(sys.argv[1],'rb') as f:
    base,_,rows=layout(f)
    for off,key,t,dims,_,size in rows:
        if t!=144: continue
        widths.add(tuple(dims))
        layers.add(key.split('.')[1])
        f.seek(base+off+58*rng.randrange(size//58))
        b=f.read(58)
        assert len(b)==58
        dst=c.create_string_buffer(70)
        assert lib.x2_repack(b,dst,1)==0
        a=rng.randbytes(256)
        v=memoryview(a).cast('b')
        trits=[((z*3**p & 255)*3>>8)-1 for group,n in [(b[:32],5),(b[32:48],5),(b[48:52],4)]
               for p in range(n) for z in group]
        dots=[sum(trits[k]*v[k] for k in range(j,j+16)) for j in range(0,256,16)]
        expected.extend(dots)
        partial=[0.,0.]
        for j,d in enumerate(dots):
            g=(b[52+j//4]>>(2*(j%4)))&3
            partial[j//8]=fma(d,gain[g],partial[j//8])
        scores.append(fma(partial[0],scale[b[56]],f32(partial[1]*scale[b[57]])))
        records+=dst.raw+a
        time.sleep(.005)
assert len(scores)==312 and len(widths)==4
print(len(layers),'layers',len(widths),'shapes',len(expected),'integer sums')
with open('build/x2fixture.h','w') as out:
    for name,typ,items in [('records','unsigned char',records),('expected','int',expected),
                           ('scores','float',scores),('scales','float',scale)]:
        print('static const',typ,name+'[] = {'+','.join(map(str,items))+'};',file=out)
