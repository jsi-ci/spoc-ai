import sys,os,csv,time,json,importlib
import numpy as np, numba as nb
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0]=[os.path.join(ROOT,'src'),os.path.join(ROOT,'official')]
from tables import *
FILES=dict(small='easy',medium='medium',large='hard')
def instance(name):
    el,P=load_instance(os.path.join(ROOT,'official/data/spoc4/kttsp/problems',FILES[name]+'.kttsp'))
    return el,P,prep(el)
def official(name):
    return importlib.import_module('evaluator_'+name).udp
class Tabs:
    """regular (100 m/s) and exception (600 m/s) earliest-arrival tables"""
    def __init__(s,N): s.N=N;s.rows=nb.typed.List();s.rh=[];s.rid=np.full((N,N),-1);s.xrows=nb.typed.List();s.xh=[];s.xid=np.full((N,N),-1)
    def add(s,f):
        z=dict(np.load(f)) if isinstance(f,str) else f; x=float(z['thr'])>100 if 'thr' in z else os.path.basename(f).split('_')[1][0]=='x'
        for q in range(len(z['I'])):
            if (z['out'][q]<1e8).any():
                if x: s.xid[z['I'][q],z['J'][q]]=len(s.xrows);s.xrows.append(z['out'][q].copy());s.xh.append(float(z['hs']))
                else: s.rid[z['I'][q],z['J'][q]]=len(s.rows);s.rows.append(z['out'][q].copy());s.rh.append(float(z['hs']))
    def fin(s): s.rh=np.array(s.rh);s.xh=np.array(s.xh);return s
def small_tabs():
    t=Tabs(49)
    for n in('rH','rL','xLH','xLL','xHH'): t.add(os.path.join(ROOT,'work',f'small_{n}.npz'))
    return t.fin()
def polish(C,P,path,ex,est,horizon=8.0):
    """exact greedy (earliest-arrival) schedule for an ordering and its exception flags; est(i,j,t,x)->table estimate"""
    hi=C[:,0]>1e7;t=0.0;T1=[];T2=[]
    for k in range(1,len(path)):
        i,j=int(path[k-1]),int(path[k]);x=bool(ex[k]);e=est(i,j,t,x)
        low=not(hi[i] and hi[j]);thr=(P['dvx'] if x else P['dv'])-2e-7
        ok=False
        for w in ((0.01,0.03,0.12) if low else (0.02,0.06,0.25)):
            if e>1e8: break
            a,b=ea_exact(C,i,j,t,e,w,thr,P['min_tof']+1e-9,2 if x else 5,0.002 if low else 0.006)
            if b<1e8: ok=True;break
        if not ok: return None
        T1.append(a);T2.append(b);t=b
    T1=np.array(T1);T2=np.array(T2);tof=T2-T1
    return np.concatenate((T1,tof,np.array(path,float)))
def check(name,x,C,P,udp=None):
    """official fitness + independent strict check of every leg (Kepler propagation of the Lambert arc)"""
    u=udp or official(name);f=u.fitness(x);n=u.n_tomatoes;t=x[:n-1];tf=x[n-1:2*n-2];p=x[2*n-2:].astype(int)
    lb,ub=u.get_bounds();inb=all(l<=v<=h for l,v,h in zip(lb,x,ub))
    dv=np.array([u.compute_transfer(int(p[k]),int(p[k+1]),t[k],tf[k]) for k in range(n-1)])
    st=np.array([dv_exact(C,int(p[k]),int(p[k+1]),t[k],tf[k]) for k in range(n-1)])
    feas=inb and f[1]==0 and f[2]==0 and f[3]==0 and f[4]<=0
    lim=P['dvx']+1e-6
    # physically valid = the converged-root solver (not only the official one) satisfies every limit
    real=feas and np.all(st<=lim) and int((st>P['dv']).sum())<=P['nx']
    return dict(score=f[0],feasible=bool(feas),physical=bool(real),fitness=[float(v) for v in f],nx=int((dv>P['dv']).sum()),dvmax=float(dv.max()),legs_official_lower=int((dv<st-1e-3).sum()))
class Log:
    """CSV log of every complete solution that was scheduled exactly and scored with the official evaluator"""
    H=['eval_no','elapsed_s','method','score_days','feasible','physically_valid','n_exceptions','surrogate_score','surrogate_evals_so_far','exception_legs','permutation']
    def __init__(s,path,t0=None):
        new=not os.path.exists(path);s.path=path;s.n=0 if new else sum(1 for _ in open(path))-1
        tf=path+'.t0'
        if not os.path.exists(tf): open(tf,'w').write(repr(t0 or time.time()))
        s.t0=float(open(tf).read())
        if new: csv.writer(open(path,'w')).writerow(s.H)
    def add(s,method,r,sur,nsur,path,ex):
        s.n+=1
        with open(s.path,'a') as f: csv.writer(f).writerow([s.n,'%.3f'%(time.time()-s.t0),method,'%.9f'%r['score'] if r else 'inf',int(r['feasible']) if r else 0,int(r['physical']) if r else 0,r['nx'] if r else '','%.6f'%sur,int(nsur),' '.join(str(k) for k in range(1,len(path)) if ex[k]),' '.join(map(str,map(int,path)))])
def save_solution(name,x,r):
    d=os.path.join(ROOT,'solutions');os.makedirs(d,exist_ok=True);f=os.path.join(d,name+'.json')
    if os.path.exists(f) and json.load(open(f))['score']<=r['score']: return False
    json.dump(dict(problem=name,score=r['score'],check=r,decisionVector=[float(v) for v in x]),open(f,'w'));return True
