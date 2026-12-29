"""Publish exactly the reviewed release, with all notices in the same commit."""
from pathlib import Path
import hashlib, sys
from huggingface_hub import CommitOperationAdd, HfApi

repo='Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF'
model='Loyal-Puli-1.5-30B-Q2_X2.gguf'
digest='7eda87966a1ac973dcd48f26c1ca7f6db666f231dadc76d83b489733226a61a0'
folder=Path(sys.argv[1])
checks=folder/'SHA256SUMS'
files={model,Path(model).with_suffix('.json').name,'README.md','NOTICE','LICENSE','LICENSE-NAL.txt','USAGE_POLICY.md'}
if hashlib.sha256(checks.read_bytes()).hexdigest()!='218121e592e40fe265b4395c03c10f584a252a9a58dc030ed2c65edede7132a7':
    raise ValueError('reviewed checksums required')
expected={name:sha for sha,name in (line.split() for line in checks.read_text().splitlines())}
if set(expected)!=files or expected[model]!=digest:raise ValueError('unexpected file list')
api=HfApi()
info=api.model_info(repo)
if info.private or any(f.rfilename==model for f in info.siblings):raise ValueError('unexpected destination state')
ops=[]
for name in sorted(files|{'SHA256SUMS'}):
    path=folder/name
    if path.is_symlink() or not path.is_file():raise ValueError(name)
    op=CommitOperationAdd(path_in_repo=name,path_or_fileobj=str(path))
    if name in expected and op.upload_info.sha256.hex()!=expected[name]:raise ValueError(name)
    ops.append(op)
print('Local upload digests verified',flush=True)
print(api.create_commit(repo_id=repo,operations=ops,parent_commit=info.sha,
    num_threads=1,commit_message='Publish Q2_X2 GGUF with manifest, attribution, terms and verified checksums'),flush=True)
