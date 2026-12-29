"""Replay every layer-zero ternary matrix against the final traced CPU decode."""
from pathlib import Path
import ctypes as c
import os, struct, subprocess, tempfile
from layout import layout

home=Path(os.environ.get('PULI_HOME',Path.home()/'local-ai/puli-x2'))
model=Path(os.environ.get('PULI_X2_FILE',home/'Loyal-Puli-1.5-30B-Q2_X2.gguf'))
trace=Path('build/day/layer-cpu')
cpu=c.CDLL(str(home/'x2-runtime/build/bin/libggml-cpu.so'))
cpu.quantize_row_q8_K.argtypes=[c.c_void_p,c.c_void_p,c.c_int64]
cpu.quantize_row_q8_K.restype=None
with model.open('rb') as f, tempfile.NamedTemporaryFile(dir='build') as fixture:
    base,_,rows=layout(f)
    mats={k:(o,d,n) for o,k,t,d,_,n in rows if t==145 and k.startswith('blk.0.')}
    if len(mats)!=6:raise ValueError('expected six layer 0 matrices')
    for key,(offset,dims,size) in sorted(mats.items()):
        width,count=dims[:2]
        blocks=width//256
        act=(trace/(key+'.input.f32')).read_bytes()
        ref=(trace/(key+'.f32')).read_bytes()
        if len(act)!=width*4 or len(ref)!=count*4 or size!=count*blocks*70:
            raise ValueError(key)
        q=c.create_string_buffer(blocks*292)
        cpu.quantize_row_q8_K(act,q,width)
        gain=next(r for r in rows if r[1]==key.replace('.weight','.out_scale'))
        if gain[2]!=0 or gain[-1]!=count*4:raise ValueError(key)
        f.seek(base+gain[0])
        fixture.write(struct.pack('<48sII',key.encode(),count,blocks))
        fixture.write(q.raw)
        fixture.write(f.read(count*4))
        fixture.write(ref)
        f.seek(base+offset)
        for i in range(0,size,1048576):
            fixture.write(f.read(min(size-i,1048576)))
    fixture.flush()
    subprocess.run(['x2/gpu.sh','--matrices',fixture.name],check=True)
