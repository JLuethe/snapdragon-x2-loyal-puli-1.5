"""Compare previously saved per-token logits. No inference."""
from array import array
from heapq import nlargest
from pathlib import Path
import sys
N=202048
def load(path):
    a=array('f')
    a.frombytes(Path(path).read_bytes())
    if not a or len(a)%N: raise ValueError('Expected complete Puli steps')
    return a
ref=load(sys.argv[1])
for name in sys.argv[2:]:
    candidate=load(name)
    if len(candidate)!=len(ref): raise ValueError('Trace length mismatch')
    first=next((i for i,(a,b) in enumerate(zip(ref,candidate)) if a!=b),None)
    err=max(abs(a-b) for a,b in zip(ref,candidate))
    print(name,'first difference (step, index)',None if first is None else divmod(first,N),'max error',err)
    if first is not None: raise SystemExit(1)
for i in range(0,len(ref),N):
    best,second=nlargest(2,ref[i:i+N])
    print('step',i//N,'top-two margin',best-second)
