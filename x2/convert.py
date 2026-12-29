"""Low-rate local Puli X2 conversion. Publish the file locally only after validation."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import time
from layout import layout

EXPECTED='e6005c21f57c8383d57fb9cb3c44c972dde7b3c69545af1fd8d9f3ce4c52182c'
CREDIT='Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), repacked to Q2_X2'
CHUNK=58*4096

def convert(source,target,guard=lambda:None):
    print(CREDIT,flush=True)
    part=target.with_suffix('.gguf.part')
    if target.exists() or part.exists():
        raise FileExistsError('Choose a fresh output name')
    if source.stat().st_size!=7603581504 or shutil.disk_usage(target.parent).free<12*2**30:
        raise ValueError('Check pinned input size and 12 GiB free space')
    repack=c.CDLL(str(Path(__file__).resolve().parents[1]/'build/repack.so')).x2_repack
    repack.argtypes=[c.c_char_p,c.c_void_p,c.c_size_t]
    original=hashlib.sha256()
    output=hashlib.sha256()
    guard()
    with source.open('rb') as f, part.open('xb') as out:
        def take(n):
            data=f.read(n)
            if len(data)!=n: raise EOFError()
            original.update(data)
            return data
        def emit(data):
            output.update(data)
            out.write(data)
        base,ftype,rows=layout(f)
        f.seek(0)
        header=bytearray(take(base))
        if ftype is None or sum(t==144 for _,_,t,*_ in rows)!=312:
            raise ValueError('Unexpected model layout')
        struct.pack_into('<I',header,ftype,145)
        cursor=0
        for off,name,t,dims,pos,size in rows:
            struct.pack_into('<IQ',header,pos,145 if t==144 else t,cursor)
            cursor+=((size//58*70 if t==144 else size)+31)&~31
        emit(header)
        buf=c.create_string_buffer(CHUNK//58*70)
        last=0
        count=0
        for off,name,t,dims,pos,size in rows:
            if not 0<=base+off-f.tell()<32: raise ValueError(name)
            take(base+off-f.tell())
            if t==144: count+=1
            while size:
                if time.monotonic()-last>2:
                    guard()
                    last=time.monotonic()
                data=take(min(size,CHUNK))
                size-=len(data)
                if t==144:
                    if len(data)%58 or repack(data,buf,len(data)//58):
                        raise ValueError('Round trip failed for '+name)
                    emit(buf.raw[:len(data)//58*70])
                else:
                    emit(data)
                # Limit the input to approximately 1 MiB/s without bursts after pauses.
                time.sleep(len(data)/1048576)
            emit(bytes((-out.tell())%32))
            if t==144 and (count%8==0 or count==1):
                print(f'{count}/312 tensors validated; {out.tell()} bytes',flush=True)
        original.update(f.read())
        if original.hexdigest()!=EXPECTED or out.tell()!=8774824512:
            raise ValueError('Input checksum or output size mismatch')
    with part.open('rb') as check:
        _,_,verified=layout(check)
        if sum(t==145 for _,_,t,*_ in verified)!=312: raise ValueError('Header mismatch')
    target.with_suffix('.json').write_text(json.dumps(dict(credit=CREDIT,source=EXPECTED,
        bytes=part.stat().st_size,sha256=output.hexdigest(),tensors=count),indent=2))
    part.rename(target)
    print('Conversion complete',target,flush=True)

if __name__=='__main__':
    convert(Path(sys.argv[1]),Path(sys.argv[2]))
