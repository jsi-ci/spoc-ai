"""Score candidates with ESA's unmodified evaluator and keep the official best. Usage: official_rank.py out.npz file1.npz ..."""
import sys,os,time,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'official'); sys.path.insert(0,'src')
import numpy as np, torch, evlog; torch.set_num_threads(1)
from multiprocessing import Pool
import morphing_udp_official as m
ARCH=[1,1,2,2,2,2,2]
def score(x):
    global U
    if 'U' not in globals(): U=m.morphing_rover_UDP()
    with torch.no_grad(): return U.fitness(np.concatenate([x.astype(np.float64),np.array(ARCH,float)]))[0]
if __name__=='__main__':
    X=[];F=[];N=[]
    for f in sys.argv[2:]:
        d=np.load(f); x=d['x']; x=x[None] if x.ndim==1 else x; g=np.atleast_1d(d['f']); X+=list(x); F+=list(g); N+=[os.path.basename(f)+'[%d]'%i for i in range(len(x))]
    lg=evlog.Log('official'); t=time.time()
    with Pool(2) as p: S=[]; [ (S.append(s),lg.add(X[i],s,30,'official_rank','OFFICIAL evaluator (ESA code)','%s fast=%.6f'%(N[i],F[i]),N[i])) for i,s in enumerate(p.imap(score,X)) ]
    lg.flush(); S=np.array(S); o=np.argsort(S); print('evaluated %d in %.0fs'%(len(S),time.time()-t)); [print('%-28s official %.6f fast %.6f'%(N[i],S[i],F[i])) for i in o[:6]]; print('mean |official-fast| %.6f'%np.abs(S-np.array(F)).mean())
    np.savez(sys.argv[1],x=X[o[0]],f=S[o[0]],arch=ARCH)
