"""Small live chat, streamed continuation and prompt reuse checks on localhost."""
import json
from pathlib import Path
import socket,subprocess,sys,time,urllib.request,urllib.error,os

binary=Path(sys.argv[1]).resolve()
model=Path(sys.argv[2]).resolve()
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port=s.getsockname()[1]
url=f'http://127.0.0.1:{port}'
credit='Based on Loyal Puli 1.5 by Loyal, Q2_X2 repack (https://loyal.ai)'
print(credit,flush=True)
def request(payload):
    req=urllib.request.Request(url+'/v1/chat/completions',payload if isinstance(payload,bytes) else json.dumps(payload).encode(),
                               {'Content-Type':'application/json'})
    return urllib.request.urlopen(req,timeout=150)
def chat(messages,stream=False):
    payload=dict(model='puli',messages=messages,temperature=0,max_tokens=96,
                 chat_template_kwargs={'reasoning_effort':'low'},stream=stream,cache_prompt=True)
    with request(payload) as response:
        actual=response.headers.get('X-Model-Credit')
        print('stream',stream,'attribution',actual,flush=True)
        if actual!=credit: raise ValueError('wrong attribution')
        if stream:
            text=''
            for line in response:
                if line.strip()==b'data: [DONE]': break
                if line.startswith(b'data: '):
                    chunk=json.loads(line[6:])
                    if chunk['choices']: text+=chunk['choices'][0]['delta'].get('content') or ''
            else: raise ValueError('missing end event')
        else:
            data=json.load(response)
            text=data['choices'][0]['message'].get('content') or ''
            print('finish',data['choices'][0]['finish_reason'],'usage',data.get('usage'),flush=True)
    print('answer',repr(text),flush=True)
    return text.strip()
p=subprocess.Popen([binary,'-m',model,'--port',str(port),'--host','127.0.0.1','-ngl','0',
    '-t','4','-tb','4','-np','1','-c','512','--no-webui','--no-warmup','--jinja'],
    env=dict(os.environ,LD_LIBRARY_PATH=str(binary.parent)))
try:
    for _ in range(200):
        if p.poll() is not None: raise RuntimeError('server exited')
        try:
            with urllib.request.urlopen(url+'/health',timeout=1): break
        except OSError: time.sleep(.15)
    else: raise TimeoutError('server startup')
    for label,body in [
        ("tools",dict(messages=[dict(role="user",content="Test")],tools="invalid",max_tokens=1)),
        ("messages",dict(messages=[{"role":"user","content":123}],max_tokens=1)),
        ("json",b'{"messages":['),
    ]:
        try:
            with request(body): raise ValueError(f"invalid {label} accepted")
        except urllib.error.HTTPError as e:
            print(label,e.code,flush=True)
            if e.code!=400: raise
    if "--errors-only" in sys.argv: sys.exit(0)
    messages=[dict(role='user',content='What is the capital of France? Reply with one word.')]
    first=chat(messages)
    if 'paris' not in first.lower(): raise ValueError('first answer')
    messages.extend([dict(role='assistant',content=first),dict(role='user',content='And Italy? One word.')])
    second=chat(messages,True)
    if 'rome' not in second.lower(): raise ValueError('follow-up answer')
    if chat(messages[:1])!=first: raise ValueError('independent replay changed')
finally:
    p.terminate()
    try: p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
