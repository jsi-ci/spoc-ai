"""Local command-line driver. All search and verification commands are offline."""
import os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'
os.environ.setdefault('MPLBACKEND','Agg')

import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import numpy as np
from problem import ROOT, IDS, official, check, encode, decode, cells, model_file
from tiny import tiny
from verify import evaluate

CHAINS={'dro': [1,5,19], 'halo':[7,20,29,34,37]}
MANIFEST=json.loads((ROOT/'runs.json').read_text())

def workspace(engine, scratch):
    """Compile exactly the acceleration kernel used for this phase."""
    work=scratch/engine
    if work.is_dir():
        return work
    work.mkdir()
    folder=ROOT if engine=='current' else ROOT/'archives'/engine
    for name in ['problem.py','facets.py','dro.npz','halo.npz','refine.py']:
        shutil.copyfile(ROOT/name,work/name)
    shutil.copyfile(folder/'search.py',work/'search.py')
    subprocess.run([os.environ.get('CXX','g++'),'-O3','-march=native','-std=c++17',
                    '-shared','-fPIC',str(folder/'kernel.cpp'),'-o',str(work/'kernel.so')],check=True)
    return work

def activate_crop(grid,number):
    # Runs 17..24 used consecutive permutations of the same incumbent.
    rng=np.random.default_rng(1284)
    for _ in range(17,number+1):
        p=decode(grid)
        rng.shuffle(p)
    k=[2,2,2,3,3,3,3,4][number-17]
    for r in p[:k]:
        r[6:]=21
        r[5]=20 if r[3]<10 else 0
    return encode(p)

def experiment(run_id,out,scratch,chain=False,prev=None):
    info=MANIFEST[run_id]
    work=workspace(info['engine'],scratch)
    omit={'engine','method','evaluations','start_ns','end_ns','best_score','best_grid','best_evaluation'}
    config={k:v for k,v in info.items() if k not in omit}
    config['out']=str(out)
    if chain:
        if run_id=='halo_20':
            prev=activate_crop(prev,20)
        config['initial']=prev
    script='refine.py' if info.get('method')=='repair' else 'search.py'
    subprocess.run([sys.executable,str(work/script),json.dumps(config)],check=True)
    best=json.loads((out/(run_id+'.best')).read_text())
    print(run_id,'identical best grid',best['grid']==info['best_grid'],flush=True)
    return best

def optimize(key,out,scratch,only=None):
    if key=='tiny':
        tiny(out)
        return
    runs=[only] if only else [key+'_'+str(i) for i in CHAINS[key]]
    summaries=[]
    prev=None
    for run_id in runs:
        best=experiment(run_id,out,scratch,only is None,prev)
        prev=best['grid']
        summaries.append(best)
    best=min(summaries,key=lambda v:v['score'])
    source=key+'_'+str(best['run'])+'#'+str(best['evaluation'])
    evaluate(key,best['grid'],out,source,best['score'],key)

def verify_saved(keys,out):
    with (out/'checks.csv').open('x') as file:
        w=csv.writer(file)
        w.writerow(['evaluation','problem','elapsed_s','score','grid','start_unix_ns','decision_vector'])
        start=time.time_ns()
        clock=time.perf_counter_ns()
        for i,k in enumerate(keys,1):
            row=json.loads((ROOT/'results'/(k+'.json')).read_text())
            x=row['decisionVector']
            udp=official(k)
            grid=encode(cells(udp,x))
            assert grid==row['grid']
            s=check(udp,x)
            elapsed=(time.perf_counter_ns()-clock)/1e9
            w.writerow([i,k,format(elapsed,'.9f'),s,grid,start,' '.join(map(str,x))])
            print(k,repr(s),flush=True)
            assert s==row['score']

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['solve','check','repeat','matrices'])
    parser.add_argument('target',nargs='?',default='all',help='tiny, dro, halo, all, or a run ID for repeat')
    parser.add_argument('--out',type=Path,default=Path('output'),help='New directory for all logs and new vectors')
    args=parser.parse_args()
    if args.action=='repeat':
        if args.target not in MANIFEST:
            parser.error('Choose a run ID in runs.json, such as halo_37')
        keys=[MANIFEST[args.target]['key']]
    else:
        if args.target not in [*IDS,'all']:
            parser.error('Expected all, tiny, dro or halo')
        keys=list(IDS) if args.target=='all' else [args.target]
    if args.action=='matrices':
        for k in keys:
            if k!='tiny':
                model_file(k)
        return
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    if args.action=='check':
        verify_saved(keys,out)
    else:
        with tempfile.TemporaryDirectory() as d:
            for k in keys:
                optimize(k,out,Path(d),args.target if args.action=='repeat' else None)

if __name__=='__main__':
    main()
