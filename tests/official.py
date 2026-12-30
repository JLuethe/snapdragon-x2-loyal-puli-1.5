"""Small paired row sample of pinned Q4_K_M and Q8_0 files using bounded HTTP ranges."""
import ctypes as c
import io, math, os
from pathlib import Path
import sys
import urllib.request
sys.path.insert(0,'x2')
from layout import layout,sizes

rev='1942c4667ec1ac4ba2c64513739f3b99390ab983'
endpoints={'Q4_K_M':16935315872,'Q8_0':29612982240}
types={12:(256,144,'q4_K'),14:(256,210,'q6_K'),8:(32,34,'q8_0')}
sizes.update({k:v[:2] for k,v in types.items()})
home=Path(os.environ.get('PULI_HOME',Path.home()/'local-ai/puli-x2'))
lib=c.CDLL(str(home/'x2-runtime/build/bin/libggml-base.so'))
def read(name,start,length):
    if not 0<length<=14*2**20:raise ValueError(length)
    url=f'https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/resolve/{rev}/Loyal-Puli-1.5-30B-{name}.gguf'
    req=urllib.request.Request(url,headers={'Range':f'bytes={start}-{start+length-1}'})
    with urllib.request.urlopen(req,timeout=40) as response:
        if response.status!=206 or response.headers['Content-Range']!=f'bytes {start}-{start+length-1}/{endpoints[name]}':
            raise ValueError('unexpected range')
        b=response.read(length+1)
        if len(b)!=length:raise EOFError()
        return b

def sample(name):
    base,_,tensors=layout(io.BytesIO(read(name,0,14*2**20)))
    mats={}
    for off,key,t,dims,_,size in tensors:
        if not key.startswith('blk.0.') or not key.endswith('.weight') or dims[1]<=1:continue
        if key.split('.')[2] not in ('ffn_gate','ffn_up','ffn_down','attn_q','attn_output','attn_gate'):continue
        n=dims[0]*12
        fn=getattr(lib,'dequantize_row_'+types[t][2])
        fn.argtypes=[c.c_void_p,c.c_void_p,c.c_int64]
        fn.restype=None
        out=(c.c_float*n)()
        fn(read(name,base+off,size//dims[1]*12),out,n)
        if not all(map(math.isfinite,out)):raise ValueError('nonfinite')
        mats[key]=(dims,types[t][2],out)
        print(name,key,types[t][2],n,flush=True)
    if len(mats)!=6:raise ValueError('missing projections')
    return mats
print('Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)',flush=True)
a,b=map(sample,endpoints)
diff=norm=total=0
for key,(dims,t,x) in a.items():
    shape,t2,y=b[key]
    if dims!=shape or t2!='q8_0':raise ValueError(key)
    d=sum((i-j)**2 for i,j in zip(x,y))
    base=sum(i*i for i in y)
    print(key,t,'relative L2',math.sqrt(d/base))
    diff+=d
    norm+=base
    total+=len(x)
print('weights',total,'relative L2',math.sqrt(diff/norm))
