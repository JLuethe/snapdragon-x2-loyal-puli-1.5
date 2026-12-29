"""Verify anonymous access, remote LFS identity and actual bytes at both ends."""
from pathlib import Path
import hashlib, json, sys
from urllib.request import Request, urlopen

repo='Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF'
model='Loyal-Puli-1.5-30B-Q2_X2.gguf'
folder=Path(sys.argv[1])
with urlopen('https://huggingface.co/api/models/'+repo+'?blobs=true',timeout=60) as r:
    info=json.load(r)
if info['private'] or info.get('gated'):raise ValueError('not publicly downloadable')
remote={s['rfilename']:s for s in info['siblings']}
base=f"https://huggingface.co/{repo}/resolve/{info['sha']}/"
with urlopen(base+'SHA256SUMS',timeout=60) as r:
    sums=r.read(4096)
if sums!=(folder/'SHA256SUMS').read_bytes():raise ValueError('checksum list')
files={name:digest for digest,name in (s.split() for s in sums.decode().splitlines())}
for name,expected in files.items():
    if name==model:
        item=remote[name]
        size=(folder/name).stat().st_size
        if item['lfs']['sha256']!=expected or item['size']!=size:raise ValueError('LFS mismatch')
        with (folder/name).open('rb') as f:
            for offset in [0,size-4096]:
                f.seek(offset)
                request=Request(base+name,headers={'Range':f'bytes={offset}-{offset+4095}'})
                with urlopen(request,timeout=90) as r:
                    if r.status!=206 or r.read(4097)!=f.read(4096):raise ValueError('download mismatch')
    else:
        with urlopen(base+name,timeout=60) as r:
            if hashlib.sha256(r.read(1000000)).hexdigest()!=expected:raise ValueError(name)
    print('verified',name,flush=True)
print('Public release verified',info['sha'])
