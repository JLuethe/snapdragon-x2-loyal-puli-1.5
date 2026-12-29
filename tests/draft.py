"""Compare a bounded greedy completion with and without a pinned DFlash2 assistant."""
import json, os, socket, subprocess, sys, time, urllib.request
from pathlib import Path

home=Path(os.environ.get('PULI_HOME',Path.home()/'local-ai/puli-x2'))
draft=home/'Glimmer-1.5-30B-DFlash2-309MiB-stock-IQ2_XXS.gguf'
assert draft.is_file()
variant=sys.argv[1]
if variant not in ('x2','neon'):raise SystemExit('expected x2 or neon')
x2=variant=='x2'
model=home/'model.gguf'
if x2:
    model=Path(os.environ.get('PULI_X2_FILE',home/'Loyal-Puli-1.5-30B-Q2_X2.gguf'))
prompt=sys.argv[2] if len(sys.argv)>2 else 'The capital of Australia is'
bin_dir=home/('x2-runtime' if x2 else 'llama.cpp-b13449')/'build/bin'
libs=str(bin_dir) if x2 else f'{home}/neon:{bin_dir}'
print('Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 repack' if x2 else
      'Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)',flush=True)

def run(enabled):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    args=[bin_dir/'llama-server','-m',model,'--host','127.0.0.1','--port',str(port),
          '-c','512','-np','1','-t','4','-tb','4','-ngl','0','--no-webui','--no-warmup']
    if enabled:
        args+=['-md',draft,'--spec-type','draft-dflash2','-td','2','-tbd','2','-ngld','0']
    p=subprocess.Popen(args,env=dict(os.environ,LD_LIBRARY_PATH=libs))
    try:
        for _ in range(250):
            if p.poll() is not None:raise RuntimeError(f'server exited {p.returncode}')
            try:
                with urllib.request.urlopen(url+'/health',timeout=1):break
            except OSError:time.sleep(.15)
        else:raise TimeoutError('server startup')
        payload=dict(prompt=prompt,temperature=0,n_predict=8,
                     return_tokens=True,cache_prompt=False)
        req=urllib.request.Request(url+'/completion',json.dumps(payload).encode(),
                                    {'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=60) as r:
            result=json.load(r)
        status=Path(f'/proc/{p.pid}/status').read_text()
        peak=int(next(l.split()[1] for l in status.splitlines() if l.startswith('VmHWM:')))
        print(enabled,result['tokens'],result['timings'],'peak KiB',peak,flush=True)
        if len(result['tokens'])!=8:raise ValueError('incomplete output')
        if enabled and not result['timings'].get('draft_n'):raise ValueError('no draft proposals')
        return result['tokens']
    finally:
        p.terminate()
        try:p.wait(8)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
if run(False)!=run(True):raise SystemExit('greedy token mismatch')
print('eight greedy tokens matched with draft enabled')
