"""Read boot journals using monotonic timestamps. Report only counts and deltas."""
import json,subprocess
from collections import Counter

def events(*filters):
    raw=subprocess.check_output(['journalctl','-b','-o','json','--no-pager',*filters])
    for line in raw.splitlines():
        item=json.loads(line)
        if isinstance(item['MESSAGE'],list):item['MESSAGE']=bytes(item['MESSAGE']).decode(errors='replace')
        yield int(item['__MONOTONIC_TIMESTAMP'])/1e6,item['MESSAGE']

errors=[(t,s.split(']')[-1].strip()) for t,s in events('-k','-g','dpu error')]
print('DPU events',Counter(s for t,s in errors))
idle=list(events('_COMM=quickshell','-g','omarchy idle'))
for key in ['process-start: screensaver','cycle-cancel','process-start: wake','dpms','idle-monitor: active']:
    times=[t for t,s in idle if key in s.lower()]
    if not times:continue
    offsets=[t-min(times,key=lambda x: abs(x-t)) for t,s in errors]
    print(key,len(times),'within +/- 5s',sum(abs(d)<=5 for d in offsets),
          'within +/- 30s',sum(abs(d)<=30 for d in offsets))
