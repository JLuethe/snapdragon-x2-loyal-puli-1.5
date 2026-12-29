"""Prepare a local, unpublished Hugging Face folder. No upload or credential access."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import time
import urllib.request

from convert import CREDIT, EXPECTED
from layout import layout

REV='1942c4667ec1ac4ba2c64513739f3b99390ab983'
ORIGINAL='ad6a4a5d11d78ff474f615746b7696e909d0e79ef97cfd47ade340968045cf10'
NAME='Loyal-Puli-1.5-30B-Q2_X2.gguf'
TERMS={
    'LICENSE':'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30',
    'LICENSE-NAL.txt':'a9ea0204df7b1a1c83b3bdef4019e388167688846f3dfa71f941ef53f0da8db3',
    'USAGE_POLICY.md':'d04f6dc1bba1bdef906c089b0e1b773dbdcc2189165f8ee776ba8f54081056af',
}
NOTICE=f"""{CREDIT}.
Modified by JLuethe for Snapdragon X2. Repacked 312 TQ1_G tensors as Q2_X2,
retaining ternary values, gains and scales. Updated GGUF tensor types, offsets,
file type and model metadata. Requires a custom build of llama.cpp b13449.
Source https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/tree/{REV}
Base model Muse Glimmer 1.5 30B by Meta. See LICENSE and USAGE_POLICY.md.
Loyal modifications are subject to LICENSE-NAL.txt including sections 10 and 11.
No endorsement by Loyal, Meta or Qualcomm is implied.
"""

def string(value):
    return struct.pack('<Q',len(value))+value

def mark(header):
    key=string(b'general.name')+struct.pack('<I',8)
    old=key+string(b'Loyal Puli 1.5')
    if header.count(old)!=1 or string(b'general.description') in header:
        raise ValueError('unrecognized GGUF metadata')
    new=key+string(b'Loyal Puli 1.5 - Q2_X2 repack by JLuethe')
    new+=string(b'general.description')+struct.pack('<I',8)
    description=CREDIT.encode()
    # Keep the existing tensor alignment and all relative byte offsets intact.
    pad=(len(old)-len(new)-len(string(description)))%32
    header=bytearray(header.replace(old,new+string(description+b' '*pad)))
    struct.pack_into('<Q',header,16,struct.unpack_from('<Q',header,16)[0]+1)
    return header

def stage(home,dest):
    print(CREDIT,flush=True)
    src=home/NAME
    if src.stat().st_size!=8774824512 or shutil.disk_usage(home).free<12*2**30:
        raise ValueError('check input size and disk space')
    dest.mkdir(mode=0o700)
    for name,digest in TERMS.items():
        url=f'https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/resolve/{REV}/{name}'
        with urllib.request.urlopen(url,timeout=30) as r:
            data=r.read(1000000)
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
        (dest/name).write_bytes(data)
    (dest/'NOTICE').write_text(NOTICE)
    target=dest/NAME
    partial=target.with_suffix('.gguf.part')
    old,new=hashlib.sha256(),hashlib.sha256()
    with src.open('rb') as f,partial.open('xb') as out:
        base,_,rows=layout(f)
        f.seek(0)
        header=f.read(base)
        old.update(header)
        changed=mark(header)
        new.update(changed)
        out.write(changed)
        while data:=f.read(1024**2):
            start=time.monotonic()
            old.update(data)
            new.update(data)
            out.write(data)
            time.sleep(max(0,1/96-(time.monotonic()-start)))
        out.flush()
        os.fsync(out.fileno())
    if old.hexdigest()!=ORIGINAL:raise ValueError('original hash')
    with partial.open('rb') as f:
        offset,_,updated=layout(f)
    if (offset!=len(changed) or [(a,b,c,d,n) for a,b,c,d,_,n in rows]!=
            [(a,b,c,d,n) for a,b,c,d,_,n in updated] or sum(r[2]==145 for r in updated)!=312):
        raise ValueError('layout mismatch')
    partial.rename(target)
    manifest=dict(credit=CREDIT,source=EXPECTED,bytes=target.stat().st_size,
                  sha256=new.hexdigest(),tensors=312,local_repack=ORIGINAL)
    target.with_suffix('.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(manifest)

if __name__=='__main__':
    home=Path(os.environ.get('PULI_HOME',Path.home()/'local-ai/puli-x2'))
    stage(home,Path(sys.argv[1]))
