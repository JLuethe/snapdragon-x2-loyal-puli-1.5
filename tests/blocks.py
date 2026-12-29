"""Inspect pinned GGUF metadata, check a gain-preserving Q2 round trip and prepare DSP fixtures."""
import random
import struct
import sys
from pathlib import Path

f = open(sys.argv[1], 'rb')
def read(fmt):
    return struct.unpack('<'+fmt, f.read(struct.calcsize('<'+fmt)))[0]

def string():
    return f.read(read('Q')).decode()

def skip(t):
    if t == 8:
        f.seek(read('Q'), 1)
    elif t == 9:
        typ = read('I')
        for _ in range(read('Q')):
            skip(typ)
    else:
        f.seek([1,1,2,2,4,4,4,1,0,0,8,8,8][t], 1)

assert f.read(4) == b'GGUF' and read('I') == 3
nt, nk = read('Q'), read('Q')
align = 32
for _ in range(nk):
    key, typ = string(), read('I')
    if key == 'general.alignment':
        align = read('I')
    else:
        skip(typ)
rows = []
for _ in range(nt):
    key = string()
    dims = [read('Q') for _ in range(read('I'))]
    typ, off = read('I'), read('Q')
    if typ == 144:
        rows.append((off,key,dims))
base = (f.tell()+align-1)//align*align
rows.sort()
print(len(rows), 'TQ1_G tensors, shapes', sorted(set(tuple(r[2]) for r in rows)))
rng = random.Random(81)
records = bytearray()
outputs = []
for off,key,dims in rows[:64]:
    f.seek(base+off)
    b = f.read(58)
    assert len(b)==58
    t = [((v*3**p & 255)*3)>>8 for group,n in [(b[:32],5),(b[32:48],5),(b[48:52],4)]
         for p in range(n) for v in group]
    q2 = bytes(sum(t[j+k]<<(2*k) for k in range(4)) for j in range(0,256,4))+b[52:]
    restored = [(q2[i//4]>>(2*(i%4)))&3 for i in range(256)]
    assert t==restored and q2[64:]==b[52:] and len(q2)==70
    a = rng.randbytes(256)
    v = memoryview(a).cast('b')
    records += b+a
    outputs.extend(sum((t[k]-1)*v[k] for k in range(j,j+16)) for j in range(0,256,16))
assert len(records)==64*314
print('Q2 round trip:',len(outputs)*16,'weights, 58 -> 70 bytes/block')
Path('build').mkdir(exist_ok=True)
with open('build/fixture.h','w') as out:
    for name,typ,items in [('data','unsigned char',records),('expected','int',outputs)]:
        print('static const',typ,name+'[] = {'+','.join(map(str,items))+'};',file=out)
