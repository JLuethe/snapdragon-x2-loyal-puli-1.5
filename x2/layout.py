"""Read only the header of the pinned GGUF, preserving unknown metadata verbatim."""
import collections
import math
import struct

# GGUF type, elements per block, bytes per block
sizes = {0:(1,4), 1:(1,2), 3:(32,20), 8:(32,34), 144:(256,58), 145:(256,70)}

def layout(f):
    def read(fmt):
        return struct.unpack('<'+fmt, f.read(struct.calcsize('<'+fmt)))[0]

    def string():
        return f.read(read('Q')).decode()

    def skip(t):
        if t == 8:
            f.seek(read('Q'),1)
        elif t == 9:
            kind, n = read('I'), read('Q')
            for _ in range(n):
                skip(kind)
        else:
            f.seek([1,1,2,2,4,4,4,1,0,0,8,8,8][t],1)

    f.seek(0)
    if f.read(4)!=b'GGUF' or read('I')!=3:
        raise ValueError('Expected GGUF v3')
    nt,nk=read('Q'),read('Q')
    align=32
    ftype=None
    for _ in range(nk):
        key,t=string(),read('I')
        if key=='general.file_type' and t==4:
            ftype=f.tell()
        if key=='general.alignment':
            align=read('I')
        else:
            skip(t)
    if align!=32:
        raise ValueError('Expected 32-byte alignment')
    rows=[]
    for _ in range(nt):
        key=string()
        dims=[read('Q') for _ in range(read('I'))]
        pos=f.tell()
        t,offset=read('I'),read('Q')
        block,size=sizes[t]
        if not dims or dims[0]%block or offset%align:
            raise ValueError(key)
        rows.append((offset,key,t,dims,pos,math.prod(dims)//block*size))
    return (f.tell()+31)&~31,ftype,sorted(rows)

if __name__=='__main__':
    import sys
    with open(sys.argv[1],'rb') as f:
        base,ftype,rows=layout(f)
    totals=collections.Counter()
    for offset,key,t,dims,pos,n in rows:
        totals[t]+=n
        if key=='token_embd.weight':
            skip=n-n//dims[1]
    print('Tensor bytes',dict(totals),'total',sum(totals.values()))
    print('One dense pass with one embedding row',sum(totals.values())-skip)
    print('Header',base,'file type offset',ftype)
    print('X2 bytes',base+sum(((n//58*70 if t==144 else n)+31)&~31 for _,_,t,_,_,n in rows))
