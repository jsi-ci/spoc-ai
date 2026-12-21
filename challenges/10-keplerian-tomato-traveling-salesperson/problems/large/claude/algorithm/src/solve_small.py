"""Small instance: exhaustive label-setting search (no label is dropped unless the beam width is exceeded)."""
import sys,time
from common import *
import beam
def main(W=400000,xc=1.0,ub=120.0,keep=300):
    el,P,C=instance('small');N=len(C);T=small_tabs();u=official('small');log=Log(os.path.join(ROOT,'logs','small_evaluations.csv'))
    adj=np.zeros(N,np.uint64)
    for i in range(N):
        for j in range(N):
            if i!=j and T.rid[i,j]>=0: adj[i]|=np.uint64(1)<<np.uint64(j)
    cost=np.zeros(N)
    for j in range(N):
        b=np.full(1100,1e9)
        for i in range(N):
            r=T.rid[i,j]
            if r>=0: b=np.minimum(b,T.rows[r][::int(round(0.1/T.rh[r]))][:1100])
        cost[j]=min(np.median(b),6)*xc
    mask=np.array([np.uint64(1)<<np.uint64(i) for i in range(N)],np.uint64);last=np.arange(N);nx=np.zeros(N,np.int64);t=np.zeros(N)
    hist=[(last.copy(),np.full(N,-1),t.copy(),np.zeros(N,np.int8))];T0=time.time();M=1<<int(np.ceil(np.log2(W*14)))
    hm=np.empty(M,np.uint64);hl=np.empty(M,np.int64);ht=np.empty(M);hp=np.empty(M,np.int64);hb=np.empty(M,np.int8);nev=0;pruned=False
    for L in range(1,N):
        hl[:]=-1;nev+=len(mask)*(N-L)
        c=beam.expand(mask,last,nx,t,t,N,T.rid,T.rows,0.0,T.rh,T.xid,T.xrows,0.0,T.xh,adj,5,cost,hm,hl,ht,hp,hb,ub)
        om,ol,ot,op,ob,os_=beam.collect(hm,hl,ht,hp,hb,c,adj,N,5,cost)
        if len(om)>W: ix=np.argpartition(os_,W)[:W];om,ol,ot,op,ob=om[ix],ol[ix],ot[ix],op[ix],ob[ix];pruned=True
        mask,last,nx,t=om,ol>>3,ol&7,ot;hist.append((last.astype(np.int16),op.astype(np.int32),t,ob))
        if L%8==0: print(L,len(om),'%.3f'%t.min(),flush=True)
    print('labels dropped by beam:',pruned,'final labels',len(t),'%.1fs'%(time.time()-T0))
    est=lambda i,j,t,x:beam._lk(T.xrows,T.xid[i,j],t,T.xh) if x else (beam._lk(T.rows,T.rid[i,j],t,T.rh) if T.rid[i,j]>=0 else 1e9)
    best=None
    for s in np.argsort(t)[:keep]:
        q=s;path=[];ex=[]
        for L in range(N-1,-1,-1):
            la,pa,tt,b=hist[L];path.append(int(la[q]));ex.append(int(b[q]));q=pa[q]
        path=path[::-1];ex=ex[::-1];x=polish(C,P,path,ex,est)
        r=check('small',x,C,P,u) if x is not None else None;log.add('label_setting+exact_polish',r,t[s],nev,path,ex)
        if r and r['physical'] and (best is None or r['score']<best[0]['score']):
            best=(r,x);save_solution('small',x,r);print('table %.4f'%t[s],r,path,[k for k in range(N) if ex[k]],flush=True)
if __name__=='__main__': main(*[float(a) if '.' in a else int(a) for a in sys.argv[1:]])
