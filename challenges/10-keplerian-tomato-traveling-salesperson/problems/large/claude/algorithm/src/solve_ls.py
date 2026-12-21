"""Restarted annealing for medium: python solve_ls.py medium seed n_restarts iters Ta Tb [warm.json]"""
import sys,glob
from common import *
from lsearch import *
def load_flat(name,N,which):
    f=Flat(N)
    for w in which: f.add(os.path.join(ROOT,'work',f'{name}_{w}.npz'))
    return f.fin()
def cand_lists(f,C,K=14,KX=5):
    N=f.N;hi=C[:,0]>1e7;med=np.full((N,N),1e9)
    I,J=np.where(f.rid>=0)
    for i,j in zip(I,J):
        r=f.rid[i,j];o=f.D[f.off[r]:f.off[r]+f.len[r]:max(1,f.len[r]//400)];med[i,j]=np.median(np.minimum(o,20.0))
    cand=np.zeros((N,K+KX),np.int64);nc=np.zeros(N,np.int64);rng=np.random.default_rng(0)
    for i in range(N):
        s=np.minimum(med[i],med[:,i]);l=[int(j) for j in np.argsort(s)[:K] if s[j]<1e8]
        x=[j for j in np.where((f.xid[i]>=0)&(hi!=hi[i]))[0]]
        if x: l+=[int(v) for v in rng.choice(x,min(KX,len(x)),replace=False)]
        cand[i,:len(l)]=l;nc[i]=len(l)
    return cand,nc
def estimator(f):
    def est(i,j,t,x):
        r=(f.xid if x else f.rid)[i,j]
        return lk(f.tab,r,t) if r>=0 else 1e9
    return est
def start_path(el,rng,sign,noise=0.4):
    inc=np.degrees(el[:,2])*sign;low=el[:,0]<1e7;key=inc+rng.normal(0,noise,len(el))
    cen=np.where(inc*sign<45,0,np.where(inc*sign<135,90,180))*sign
    key=np.where(low,cen+(0.0 if False else 0)+np.where(cen*sign==90,0.01,np.where((cen==0)==(sign>0),-60,60))+rng.normal(0,1e-3,len(el)),key)
    return np.argsort(key).astype(np.int64)
def finalize(name,C,P,u,f,p,log,method,sur,nev,NX=5):
    ex,v=flags(f.tab,p,NX);x=polish(C,P,p,ex,estimator(f));r=check(name,x,C,P,u) if x is not None else None
    log.add(method,r,v,nev,p,ex)
    if r and r['physical'] and save_solution(name,x,r): return r,True
    return r,False
if __name__=='__main__':
    name,seed,nr,iters,Ta,Tb=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(float(sys.argv[4])),float(sys.argv[5]),float(sys.argv[6])
    which=dict(medium=('rH','rL','xLH','xHH'))[name]
    el,P,C=instance(name);N=len(C);f=load_flat(name,N,which);cand,nc=cand_lists(f,C);u=official(name)
    log=Log(os.path.join(ROOT,'logs',f'{name}_evaluations_{seed}.csv'));tot=0
    for s in range(nr):
        rng=np.random.default_rng(seed*1000+s);p=start_path(el,rng,1 if s%2 else -1)
        t=time.time();b,bp,cur,acc,nev=anneal(f.tab,p,P['nx'],cand,nc,Ta,Tb,iters,seed*1000+s,3.0,10);tot+=nev
        r,new=finalize(name,C,P,u,f,bp,log,f'anneal(Ta={Ta},Tb={Tb},it={iters},seed={seed*1000+s})',b,tot)
        print(s,'sign',1 if s%2 else -1,'table %.4f'%b,'official %.5f phys %s'%(r['score'],r['physical']) if r else 'polish failed','acc %.3f'%(acc/nev),'%.0fs %.2f us/ev'%(time.time()-t,(time.time()-t)/nev*1e6),'NEW BEST' if new else '',flush=True)
