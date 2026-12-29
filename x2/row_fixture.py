"""Build 12 complete layer-0 FFN rows from the converted file and a traced prompt."""
from pathlib import Path
import ctypes as c
import sys,struct
from layout import layout
d=Path('build/day/trace-x2')
cpu=c.CDLL(str(Path(sys.argv[2]).resolve()))
act=(d/'rotated.f32').read_bytes()[:6656*4]
assert len(act)==6656*4
q=c.create_string_buffer(26*292)
cpu.quantize_row_q8_K(act,q,c.c_int64(6656))
with open(sys.argv[1],'rb') as f:
    base,_,rows=layout(f)
    def read(key,n,t):
        off,_,kind,dims,_,size=next(row for row in rows if row[1]=='blk.0.ffn_gate.'+key)
        assert t==kind and n<=size
        f.seek(off+base)
        b=f.read(n)
        assert len(b)==n
        return b
    w=read('weight',12*26*70,145)
    gain=read('out_scale',12*4,0)
out=Path('build/x2hex')
out.mkdir(exist_ok=True)
with (out/'rows.bin').open('wb') as fo:
    for b in (q.raw,w,gain,(d/'projection.f32').read_bytes()[:48],(d/'output.f32').read_bytes()[:48]):
        fo.write(b)
