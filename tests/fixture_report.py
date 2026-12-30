"""Summarize fixture data, omitting the first (pool initialization) parallel sample."""
import csv
from pathlib import Path
from statistics import median
import sys
folder=Path(sys.argv[1] if len(sys.argv)>1 else 'build/day')
for mask in ('0-17','6-17'):
    with (folder/f'fixture-{mask}.csv').open() as stream:
        data=list(csv.reader(stream))
    print('mask',mask,'min / median / max')
    for name in sorted({r[1] for r in data if r[0]=='ns'}):
        times=[float(r[3]) for r in data if r[0]=='ns' and r[1]==name]
        if len(times)!=5:raise ValueError(name)
        print(name,'ns',min(times),median(times),max(times))
    print('reference 12 workers, one sample us',next(r[2] for r in data if r[0]=='workers_ref'))
    for n in (4,6,8,10,12,14,16,18):
        times=[float(r[2]) for r in data if r[0]=='workers_x2' and r[1]==str(n)][1:]
        if n>12 and mask=='6-17':continue
        if len(times)!=5:raise ValueError(n)
        print(n,'workers us',min(times),median(times),max(times))
