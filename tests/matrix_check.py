"""Validate the suite with mocked subprocesses. No weights, devices or inference."""
from collections import Counter, defaultdict
from io import BytesIO, StringIO
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json, os, struct
import matrix

groups=defaultdict(list)
for name,item in matrix.cases():groups[name].append(item)
assert len(groups)==14 and sum(map(len,groups.values()))==56
assert Counter(x.mode for x in groups['random'])==dict(neon=5,x2=5,fused=5,reference=5)
assert [x.threads for x in groups['threads']]==[4,6,8,10,12,14,16,18]
assert [x.fill for name,g in groups.items() if name.startswith('prompt-') for x in g]==[32,128,512,2048]
assert [x.steps for name,g in groups.items() if name.startswith('decode-') for x in g]==[32,128,256]
assert all(x.fill+x.steps<=4096 for g in groups.values() for x in g)
assert groups['retrieve'][0].expected in groups['retrieve'][0].prompt

def fake(command,stderr,stdout,env):
    assert command[1:4]==['tests/guard.py','taskset','-c']
    assert command[5]=='tests/completion.sh'
    steps=int(command[7])
    quant='PULI_TEST_Q8' in env
    sample=struct.pack('f',1.25 if quant else 1.)*202048
    stderr.write(b'Before 37.1 {}\nload_ms=1\nfirst_ms=2\n')
    stderr.write(b'id 1\n'*steps)
    stderr.write(b'answer=5061726973\nsample=0 prompt=2 prefill_ms=1 remaining_ms=2\n')
    stderr.write(b'total_ms=4\nAfter (38.0, {}) peak C 38.5 peak RSS KiB 1000\n')
    return SimpleNamespace(stdout=BytesIO(sample*steps),wait=lambda:0)

with TemporaryDirectory() as tmp,patch.object(matrix.time,'sleep'), \
     patch.object(matrix.subprocess,'Popen',side_effect=fake), \
     patch.object(matrix.subprocess,'check_output') as check,redirect_stdout(StringIO()):
    cwd=Path.cwd()
    try:
        os.chdir(tmp)
        Path('build').mkdir()
        check.side_effect=[b'0','',b'100','']
        out=matrix.run('kv',groups['kv'][:2])
        rows=[json.loads(line) for line in (out/'results.jsonl').read_text().splitlines()]
        assert rows[1]['quality'] and rows[1]['kv_logit_relative_l2']==.25
        assert rows[1]['ids_match'] and rows[1]['peak_c']==38.5
        for name,seq in [('startup',[b'20']),('startup',[b'0','',b'0']),('reference',[b'0','dpu error'])]:
            check.side_effect=seq
            try:matrix.run(name,groups[name])
            except RuntimeError:pass
            else:raise AssertionError(name)
    finally:
        os.chdir(cwd)
print('14 groups, 56 invocations planned. Dry-run parsing, cache guards and warning stop passed.')
