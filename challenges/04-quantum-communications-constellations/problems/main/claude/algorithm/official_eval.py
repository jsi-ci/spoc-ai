"""Scores decision vectors with the UNMODIFIED official code and appends every evaluation to a CSV.
usage (python 3.9 + pykep 2.6): official_eval.py <solutions.npy> <log.csv> <t0 unix seconds> <tag>"""
import os,sys,time,csv,warnings; warnings.filterwarnings('ignore')
src,log,t0,tag=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
here=os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(here,'official')); sys.path.insert(0,'.')
import numpy as np
from multiprocessing import Pool
import constellations_udp as C
def clean(v): return [float(a) for a in v[:10]]+[int(round(a)) for a in v[10:20]]
def f(v):
    r=C.udp.fitness(clean(v)); return [float(a) for a in r],time.time()
if __name__=='__main__':
    X=np.load(src); lb,ub=map(np.array,C.udp.get_bounds()); assert np.all(X>=lb)&np.all(X<=ub),'bounds'
    with Pool(2) as p: R=p.map(f,X,chunksize=2)
    F=np.array([r for r,_ in R]); feas=(F[:,2]<0)&(F[:,3]<0)
    new=not os.path.exists(log); n0=0 if new else sum(1 for _ in open(log))-1
    with open(log,'a',newline='') as h:
        w=csv.writer(h)
        if new: w.writerow(['eval_id','elapsed_s','stage','J1','J2','rover_constraint','sat_constraint','feasible','set_score_so_far']+['a1','e1','i1','w1','eta1','a2','e2','i2','w2','eta2','S1','P1','F1','S2','P2','F2','r1','r2','r3','r4'])
        for k,(v,(r,t)) in enumerate(zip(X,R)):
            w.writerow([n0+k+1,f'{t-t0:.3f}',tag,*(f'{a:.12g}' for a in r),int(feas[k]),f'{C.combine_scores([list(a) for a in F[:k+1][feas[:k+1]]]):.6f}',*map(repr,clean(v))])
    print('n',len(X),'feasible',feas.sum(),'OFFICIAL SCORE (combine_scores): %.4f'%C.combine_scores([list(a) for a in F[feas]]))
    np.save(src.replace('.npy','_F.npy'),F)
