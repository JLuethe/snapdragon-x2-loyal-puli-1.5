"""List the post-resume checks by default. Execute only the explicitly named group."""
from pathlib import Path
from array import array
from math import sqrt
from dataclasses import dataclass
from collections import defaultdict
from statistics import median
import argparse, hashlib, json, os, random, re, subprocess, tempfile, time

@dataclass
class Run:
    mode:str='x2'
    threads:int=4
    prompt:str='Hello'
    steps:int=2
    fill:int=0
    suffix:str=' Continue:'
    mask:str='0-17'
    q8:bool=False
    expected:str=''

def cases():
    yield 'reference',Run(mode='reference',threads=12)
    yield 'startup',Run()
    yield 'startup',Run()
    rng=random.Random(145)
    for _ in range(5):
        modes=['reference','neon','fused','x2']
        rng.shuffle(modes)
        for m in modes:yield 'random',Run(mode=m)
    for n in [4,6,8,10,12,14,16,18]:
        yield 'threads',Run(threads=n)
    for _ in range(5):
        masks=['0-17','6-17']
        rng.shuffle(masks)
        for mask in masks:yield 'affinity',Run(threads=12,mask=mask)
    for length in [32,128,512,2048]:
        yield f'prompt-{length}',Run(steps=1,fill=length)
    for length in [32,128,256]:
        yield f'decode-{length}',Run(steps=length,prompt='The river flows')
    for prompt,expected in [('The capital of France is','Paris'),('19 - 7 =','12'),('Die Hauptstadt von Deutschland ist','Berlin')]:
        for quant in [False,True]:yield 'kv',Run(prompt=prompt,q8=quant,steps=3,expected=expected)
    for quant in [False,True]:
        yield 'retrieve',Run(prompt='The archive access word is JADE.\n',fill=2048,
                             suffix='\nQuestion: What is the archive access word?\nAnswer:',steps=12,q8=quant,expected='JADE')

def run(group,items):
    directory=Path(tempfile.mkdtemp(prefix=group+'-',dir='build'))
    print(directory,flush=True)
    home=Path(os.environ.get('PULI_HOME',Path.home()/'local-ai/puli-x2'))
    hashes={}
    previous=None
    times=defaultdict(list)
    for index,case in enumerate(items):
        log=directory/f'{index:02}.log'
        target=home/('Loyal-Puli-1.5-30B-Q2_X2.gguf' if case.mode=='x2' else 'model.gguf')
        cached=int(subprocess.check_output(['fincore','--bytes','--noheadings','--output','RES',target]))
        if group=='startup' and index==1 and not cached:
            raise RuntimeError('no warm pages remained')
        if group=='startup' and index==0 and cached:
            raise RuntimeError('startup requires an untouched checkpoint; system caches left intact')
        env={k:v for k,v in os.environ.items() if not k.startswith('PULI_') or k=='PULI_HOME'}
        env.update(PULI_TEST_THREADS=str(case.threads),PULI_TEST_CTX='4096' if case.fill>=512 else '512',
                   PULI_EXTENDED='1')
        if case.q8:env['PULI_TEST_Q8']='1'
        if case.fill:env.update(PULI_TEST_FILL=str(case.fill),PULI_TEST_SUFFIX=case.suffix)
        command=['python','tests/guard.py','taskset','-c',case.mask,'tests/completion.sh',case.mode,
                 str(case.steps),case.prompt]
        start=int(time.time())
        trace=bytearray()
        with log.open('wb') as f:
            proc=subprocess.Popen(command,stderr=f,stdout=subprocess.PIPE,env=env)
            h=hashlib.sha256()
            count=0
            for buf in iter(lambda:proc.stdout.read(1048576),b''):
                if group in ("kv","retrieve"):trace.extend(buf)
                h.update(buf)
                count+=len(buf)
            if proc.wait() or count!=case.steps*202048*4:raise RuntimeError(log)
        info=log.read_text(errors='replace')
        answer=bytes.fromhex(re.search(r'^answer=(.*)$',info,re.M)[1]).decode(errors='replace')
        record=dict(case=vars(case),cache_bytes=cached,sha256=h.hexdigest(),answer=answer,
                    ids=[int(x) for x in re.findall(r'^id (\d+)$',info,re.M)],
                    **{k:float(re.search(r'\b'+k+r'=([0-9.]+)',info)[1]) for k in
                       ['load_ms','first_ms','prefill_ms','remaining_ms','total_ms']})
        if len(record['ids'])!=case.steps:raise ValueError('incomplete token log')
        record['prompt_tokens']=int(re.search(r'sample=0 prompt=(\d+)',info)[1])
        if case.fill and record['prompt_tokens']!=case.fill:raise ValueError('wrong prompt length')
        record['start_c']=float(re.search(r'^Before ([0-9.]+)',info,re.M)[1])
        record['end_c']=float(re.search(r'^After \(([0-9.]+)',info,re.M)[1])
        record['peak_c']=float(re.search(r'peak C ([0-9.]+)',info)[1])
        record['peak_kib']=int(re.search(r'peak RSS KiB (\d+)',info)[1])
        record['quality']=case.expected.lower() in answer.lower() if case.expected else None
        if trace:
            logits=array('f',trace)
            if not case.q8:
                previous=logits,record['ids']
            else:
                base,ids=previous
                common=next((i+1 for i,(a,b) in enumerate(zip(ids,record['ids'])) if a!=b),case.steps)
                # After the first token mismatch the models see different histories.
                stop=common*202048
                record['same_history_steps']=common
                record['kv_logit_relative_l2']=sqrt(sum((a-b)**2 for a,b in zip(base[:stop],logits[:stop]))/
                                                     sum(a*a for a in base[:stop]))
                record['ids_match']=ids==record['ids']
        with (directory/'results.jsonl').open('a') as f:print(json.dumps(record),file=f)
        print(index,case.mode,case.threads,record['peak_c'],record['quality'],flush=True)
        key=(case.prompt,case.steps,case.fill,case.q8)
        if hashes.setdefault(key,h.hexdigest())!=h.hexdigest():raise ValueError('logit drift')
        warnings=subprocess.check_output(['journalctl','-k','-b','--since',f'@{start}','-p','warning','-o','cat'],text=True)
        if re.search('nvme|PCIe|AER:|dpu error|hung task|BTRFS|out of memory',warnings,re.I):
            raise RuntimeError('New kernel warning, stop and inspect')
        if record['quality'] is False:
            print('Answer did not contain expected text',case.expected)
        times[case.mode,case.threads,case.mask,case.q8].append(record['total_ms'])
        if index+1<len(items):time.sleep(5)
    for k,a in times.items():print(k,'total_ms min/median/max',min(a),median(a),max(a))
    return directory

if __name__=='__main__':
    groups=defaultdict(list)
    for name,item in cases():groups[name].append(item)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--run',choices=list(groups))
    args=cli.parse_args()
    if args.run:
        Path('build').mkdir(exist_ok=True)
        run(args.run,groups[args.run])
    else:
        for name,items in groups.items():print(name,len(items),'invocations')
