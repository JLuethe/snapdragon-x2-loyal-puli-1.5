#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

home = Path(os.getenv('PULI_HOME', Path.home()/'local-ai/puli-x2'))
bin_dir = home/'llama.cpp-b13449/build/bin'
credit = 'Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)'


def run(mode, threads, pp, tg, reps, model='model.gguf', flags=()):
    variant = home/mode
    if mode != 'fused' and not (variant/'libggml-cpu.so.1').exists():
        raise FileNotFoundError(variant)
    env = dict(os.environ, LD_LIBRARY_PATH=f'{variant}:{bin_dir}')
    cmd = [bin_dir/'llama-bench', '-m', home/model, '-ngl', '0', '-p', str(pp),
           '-n', str(tg), '-t', str(threads), '-r', str(reps), '-o', 'json', *flags]
    data = json.loads(subprocess.check_output(cmd, env=env, timeout=900))
    if not data:
        raise ValueError('no benchmark rows')
    for row in data:
        row['credit'] = credit
        row['mode'] = mode
        row['model_filename'] = model
        row['median_ts'] = statistics.median(row['samples_ts'])
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--threads', default='12')
    cli.add_argument('--modes', default='reference,neon,fused')
    cli.add_argument('--pp', type=int, default=0)
    cli.add_argument('--tg', type=int, default=32)
    cli.add_argument('--reps', type=int, default=3)
    args = cli.parse_args()
    print(credit, file=sys.stderr)
    for threads in map(int,args.threads.split(',')):
        for mode in args.modes.split(','):
            if mode not in ('reference','neon','fused'):
                cli.error('invalid variant')
            for row in run(mode,threads,args.pp,args.tg,args.reps):
                print(json.dumps(row),flush=True)
