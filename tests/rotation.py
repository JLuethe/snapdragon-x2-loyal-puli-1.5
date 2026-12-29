"""Isolate input scaling from the 512-wide FWHT for a real layer-zero activation."""
from pathlib import Path
import struct,sys,math
sys.path.insert(0,'x2')
from layout import layout
trace=Path('build/day/trace-x2')
def f(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]
def vector(key):
    return struct.unpack('<6656f',(trace/(key+'.f32')).read_bytes())
with open(sys.argv[1],'rb') as model:
    base,_,rows=layout(model)
    off,_,t,dims,_,size=next(r for r in rows if r[1]=='blk.0.ffn_gate.in_scale')
    assert t==0 and dims[0]==6656
    model.seek(base+off)
    scale=struct.unpack('<6656f',model.read(size))
x=[f(a*b) for a,b in zip(vector('input'),scale)]
assert tuple(x)==vector('scaled')
norm=f(1/f(math.sqrt(512)))
x=[f(v*norm) for v in x]
for i in range(9):
    n=1<<i
    for j in range(0,len(x),n*2):
        for k in range(j,j+n):
            x[k],x[k+n]=f(x[k]+x[k+n]),f(x[k]-x[k+n])
assert tuple(x)==vector('rotated')
print('6656 input-scale products and 13 normalized 512-point transforms exact')
