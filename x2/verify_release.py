"""Verify the on-disk release candidate against the digest recorded during staging."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

from stage import CREDIT, EXPECTED, NAME, NOTICE, ORIGINAL, TERMS
from layout import layout


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(1024**2):
            h.update(chunk)
            if len(chunk)==1024**2:
                time.sleep(.007)
    return h.hexdigest()


def verify(folder):
    print(CREDIT,flush=True)
    model=folder/NAME
    meta=model.with_suffix('.json')
    manifest=json.loads(meta.read_text())
    if manifest != dict(credit=CREDIT,source=EXPECTED,bytes=model.stat().st_size,
                        sha256=manifest['sha256'],tensors=312,local_repack=ORIGINAL):
        raise ValueError('manifest mismatch')
    with model.open('rb') as f:
        base,ftype,rows=layout(f)
        f.seek(0)
        header=f.read(base)
        if (not ftype or int.from_bytes(header[ftype:ftype+4],'little')!=145 or
            CREDIT.encode() not in header or sum(t==145 for _,_,t,*_ in rows)!=312):
            raise ValueError('header mismatch')
    if (folder/'NOTICE').read_text()!=NOTICE:
        raise ValueError('modification notice mismatch')
    for name,sha in {**TERMS,NAME:manifest['sha256']}.items():
        if digest(folder/name)!=sha: raise ValueError(name)
    allowed={*TERMS,NAME,meta.name,'NOTICE','README.md','SHA256SUMS'}
    if any(p.name not in allowed or p.is_symlink() for p in folder.iterdir()):
        raise ValueError('unexpected release contents')
    shutil.copyfile(Path(__file__).resolve().parents[1]/'hf/CANDIDATE.md',folder/'README.md')
    checks=[]
    for name in sorted(allowed-{'SHA256SUMS'}):
        sha=manifest['sha256'] if name==NAME else digest(folder/name)
        checks.append(f'{sha}  {name}\n')
    (folder/'SHA256SUMS').write_text(''.join(checks))
    print('Verified candidate and terms',manifest['bytes'],manifest['sha256'])

if __name__=='__main__':
    verify(Path(sys.argv[1]))
