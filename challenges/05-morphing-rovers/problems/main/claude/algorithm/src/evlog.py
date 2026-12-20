"""Append-only CSV log of every evaluated solution. Clock starts at the first optimisation run (logs/opt_t0.txt)."""
import os,time,csv,hashlib,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T0F=R+'/logs/opt_t0.txt'
if not os.path.exists(T0F): open(T0F,'w').write(repr(time.time()))
T0=float(open(T0F).read())
COLS=['run','eval_in_run','elapsed_s','stage','kind','score','n_reached','param_hash','representation','checkpoint']
class Log:
    def __init__(s,run):
        s.run=run; s.n=0; s.fn=R+'/logs/evals_%s.csv'%run; new=not os.path.exists(s.fn)
        if not new: s.n=sum(1 for _ in open(s.fn))-1
        s.f=open(s.fn,'a',newline='',buffering=1<<16); s.w=csv.writer(s.f); 
        if new: s.w.writerow(COLS)
    def add(s,x,score,nreach,stage,kind,rep='',ck=''):
        s.n+=1; s.w.writerow([s.run,s.n,'%.3f'%(time.time()-T0),stage,kind,'%.6f'%score,nreach,hashlib.blake2b(np.ascontiguousarray(x).tobytes(),digest_size=8).hexdigest(),rep,ck])
    def flush(s): s.f.flush()
