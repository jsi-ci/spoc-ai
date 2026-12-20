"""Orchestrate the original selected 28-craft branch with isolated LP stages.

The original solve.py search --reprice --dive invokes two HiGHS interfaces within
one process. In the reference wheel this can leave the private solver's initial
solution empty. The same original routines run in separate processes here.
No search operator or parameter is changed and no archived optimized starting
state is provided.
"""
import argparse,json,os,sys,time
from pathlib import Path
import numpy as np

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['prepare','dive','search','refine']);p.add_argument('source',type=Path);p.add_argument('solver',type=Path);p.add_argument('--search-only',action='store_true');a=p.parse_args()
    source=a.source.resolve();solver=a.solver.resolve();sys.path.insert(0,str(source))
    from esa_udp import udp
    if a.stage=='prepare':
        from patterns import parameters,columns
        from pricing import price
        from solve import compile_kernels
        solver.mkdir(parents=True,exist_ok=False);os.chdir(solver)
        Path('run.json').write_text(json.dumps({'origin_unix':time.time()}))
        z=parameters(udp);np.savez('constants.npz',**z)
        r,ph=columns(**z,threshold=28);print('Retained columns',len(r),flush=True)
        if len(r)!=293888:raise RuntimeError('Column sets differ')
        np.savez_compressed('cols.npz',r=r,p=ph);np.savez_compressed('lp28.npz',**price(z['y'],r,28))
        compile_kernels()
    elif a.stage=='dive':
        from partial.fast import dive
        os.chdir(solver);z=dict(np.load('constants.npz'));r=np.load('cols.npz')['r'];lp=np.load('lp28.npz')
        for seed in ([14] if a.search_only else [13,14,16]):
            dive(z['y'],r,lp['rc'],lp['x'],28,seed,seed+1,width=1300)
    elif a.stage=='search':
        from search import wave
        from evaluate import Ledger,decode
        os.chdir(solver);origin=json.loads(Path('run.json').read_text())['origin_unix']
        configs=[(14,10300,60000,'search.txt')] if a.search_only else [(13,14500,55000,'w28_13.txt'),(14,10300,60000,'search.txt'),(16,2600,85000,'w28_16.txt')]
        for seed,size,steps,name in configs:
            prefix=np.loadtxt(f'seed28-{seed}.txt',dtype=int);wave(28,size,steps,24,seed,name,prefix)
        log=Ledger(udp,origin,'.');decode(log,[name for seed,size,steps,name in configs])
    else:
        from soft import refine,decode_soft
        from evaluate import Ledger,Polish,active
        os.chdir(solver);origin=json.loads(Path('run.json').read_text())['origin_unix']
        # Actual recorded parent row indices and original 36-round, 40,000-step configuration.
        refine(28,[('w28_13.txt',7),('search.txt',20),('w28_16.txt',3)],2,'refine.txt',36,40000)
        refined_dir=Path('selected-refinement');refined_dir.mkdir()
        refined=Ledger(udp,origin,refined_dir);decode_soft(refined,['refine.txt'])
        pairs=active(udp,json.loads((refined_dir/'best_x.json').read_text()))
        refined.assess(Polish(udp).refine(pairs,seed=12,sweeps=25,radius=5),'extra-sweeps')
if __name__=='__main__':main()
