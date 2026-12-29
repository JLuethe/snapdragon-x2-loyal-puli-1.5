"""Short, scored continuation probes, each with fresh context. No throughput loop."""
from pathlib import Path
import json,re,subprocess
from array import array

cases=[
    ('subtraction','19 - 7 =',r'12\b'),
    ('Python','>>> len("planet")\n',r'6\b'),
    ('English','The capital of Japan is',r'Tokyo\b'),
    ('Spanish','La capital de Francia es',r'Par[ií]s\b'),
    ('French',"La capitale de l’Italie est",r'Rome\b'),
    ('German','Die Hauptstadt von Deutschland ist',r'Berlin\b'),
    ('Chinese','中国的首都是',r'北京'),
    ('Japanese','日本の首都は',r'東京'),
]
def run(mode):
    raw=Path('build/day')/f'quality-{mode}.bin'
    log=raw.with_suffix('.log')
    with raw.open('wb') as out,log.open('wb') as err:
        subprocess.run(['tests/completion.sh',mode,'3',*[c[1] for c in cases]],
                       stdout=out,stderr=err,check=True)
    logits=array('f',raw.read_bytes())
    if len(logits)!=202048*3*len(cases):raise ValueError('short trace')
    answers=re.findall(r'^answer=(.+)$',log.read_text(errors='replace'),re.M)
    if len(answers)!=len(cases):raise ValueError('missing answers')
    return logits,[bytes.fromhex(s).decode(errors='replace').strip() for s in answers]

if __name__=='__main__':
    print('Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)')
    print('Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 repack',flush=True)
    a,text=run('neon')
    b,other=run('x2')
    if a.tobytes()!=b.tobytes() or text!=other:raise ValueError('numerical drift')
    score=0
    for (name,prompt,pattern),answer in zip(cases,text):
        good=bool(re.match(pattern,answer,re.I))
        print(name,good,json.dumps(answer,ensure_ascii=False))
        score+=good
    print('exact logits',len(a),'expected prefixes',score,'of',len(cases))
    if score<7:raise SystemExit('prefix regression')
