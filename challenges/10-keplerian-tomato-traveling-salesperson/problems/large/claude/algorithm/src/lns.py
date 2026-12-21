"""Window re-optimisation: positions a..b of the path are re-ordered by a beam search over (visited subset, last,
exceptions used) -> earliest arrival; complete windows are ranked by the cost-to-go F of the untouched tail."""
import numpy as np, numba as nb, math
from lsearch import lk,PEN
from lsbig import forward,backward,ev,G,DG,adv
from ringbeam import held_karp
@nb.njit(cache=True)
def wmatrix(tab,nd,t0,t1,ns,q):
    """static leg-time matrix of the window nodes: q-quantile of the EA duration over [t0,t1]"""
    m=len(nd);c=np.full((m,m),6.0);v=np.empty(ns)
    for i in range(m):
        for j in range(m):
            if i==j: continue
            r=tab[5][nd[i],nd[j]]
            if r<0:
                if tab[6][nd[i],nd[j]]>=0: c[i,j]=1.5
                continue
            for s in range(ns):
                t=t0+(t1-t0)*(s+0.5)/ns;e=lk(tab,r,t);v[s]=min(e-t,6.0) if e<1e8 else 6.0
            v2=np.sort(v);c[i,j]=v2[min(ns-1,int(q*ns))]
    return c
@nb.njit(cache=True)
def wbeam(tab,p,a,b,T,F,B,Ew,xflag,W,K,pi,al,noise,seed):
    """returns (value, new segment, exception flags of the legs entering a..b+1)"""
    np.random.seed(seed);n=len(p);m=b-a+1;nd=p[a:b+1].copy()
    s0=np.zeros((W,2),np.uint64);last=np.full(W,-1,np.int64);tm=np.empty(W);H=np.empty(W);xu=np.zeros(W,np.int64)
    s1=s0.copy();last1=last.copy();tm1=tm.copy();H1=H.copy();xu1=xu.copy()
    PA=np.empty((m,W),np.int32);LA=np.empty((m,W),np.int16);XA=np.empty((m,W),np.int8)
    tot=0.0
    for i in range(m): tot+=-2*al*pi[i]
    n0=1;tm[0]=T[a-1] if a>0 else 0.0;H[0]=tot
    CM=W*K;cs=np.empty(CM);ct=np.empty(CM);cp=np.empty(CM,np.int32);cj=np.empty(CM,np.int16);cx=np.empty(CM,np.int8)
    HM=1
    while HM<4*W: HM*=2
    hu=np.empty(HM,np.int64);tmp=np.empty(2*m);sc=np.empty(2*m);tj=np.empty(2*m,np.int64);tx=np.empty(2*m,np.int64);hor=T[min(b+1,n-1)]+1.3
    for L in range(m):
        q=0
        for s in range(n0):
            i=last[s];t=tm[s];e=0;pr=nd[i] if i>=0 else (p[a-1] if a>0 else -1)
            for j in range(m):
                if (s0[s,j>>6]>>np.uint64(j&63))&np.uint64(1): continue
                if pr<0: tmp[e]=0.0;tj[e]=j;tx[e]=0;sc[e]=H[s]+2*al*pi[j]-al*pi[j];e+=1;continue
                r=tab[5][pr,nd[j]];x=tab[6][pr,nd[j]];A=1e9
                if r>=0:
                    A=lk(tab,r,t)
                    if A<hor: tmp[e]=A;tj[e]=j;tx[e]=0;sc[e]=A+H[s]+al*pi[j];e+=1
                if x>=0 and xu[s]<Ew:
                    c=lk(tab,x,t)
                    if c<A-0.05 and c<hor: tmp[e]=c;tj[e]=j;tx[e]=1;sc[e]=c+H[s]+al*pi[j]+0.3;e+=1
            if e==0: continue
            if noise>0:
                for k in range(e): sc[k]+=noise*np.random.random()
            if e>K: o=np.argsort(sc[:e])[:K]
            else: o=np.arange(e)
            for k in o: cs[q]=sc[k];ct[q]=tmp[k];cp[q]=s;cj[q]=tj[k];cx[q]=tx[k];q+=1
        if q==0: return 1e9,nd,np.zeros(m+1,np.int8)
        kth=min(q,int(1.8*W))
        if kth<q: th=np.partition(cs[:q],kth-1)[kth-1];idx=np.where(cs[:q]<=th)[0]
        else: idx=np.arange(q)
        idx=idx[np.argsort(cs[idx])];hu[:]=-1;n1=0
        for k in idx:
            s=cp[k];j=cj[k];w0=s0[s,0];w1=s0[s,1]
            if j<64: w0|=np.uint64(1)<<np.uint64(j)
            else: w1|=np.uint64(1)<<np.uint64(j-64)
            x2=xu[s]+cx[k];h=w0*np.uint64(0x9E3779B97F4A7C15)^(w1*np.uint64(0xBF58476D1CE4E5B9));h^=h>>np.uint64(29);h=(h+np.uint64(j*8+x2))*np.uint64(0x94D049BB133111EB);h^=h>>np.uint64(32)
            u=np.int64(h&np.uint64(HM-1));w=-1
            while hu[u]>=0:
                z=hu[u]
                if s1[z,0]==w0 and s1[z,1]==w1 and last1[z]==j and xu1[z]==x2: w=z;break
                u=(u+1)&(HM-1)
            if w>=0:
                if ct[k]>=tm1[w]: continue
            else:
                if n1>=W: break
                w=n1;n1+=1;hu[u]=w
            s1[w,0]=w0;s1[w,1]=w1;last1[w]=j;tm1[w]=ct[k];xu1[w]=x2;H1[w]=H[s]+2*al*pi[j];PA[L,w]=s;LA[L,w]=j;XA[L,w]=cx[k]
        s0,s1=s1,s0;last,last1=last1,last;tm,tm1=tm1,tm;H,H1=H1,H;xu,xu1=xu1,xu;n0=n1
    bv=1e9;bs=-1;bx=0
    for s in range(n0):
        if b+1<n:
            i=nd[last[s]];j=p[b+1];r=tab[5][i,j];x=tab[6][i,j];A=lk(tab,r,tm[s]) if r>=0 else 1e9;xx=0
            if x>=0 and xu[s]<Ew:
                c=lk(tab,x,tm[s])
                if c<A: A=c;xx=1
            if A>1e8: continue
            v=ev(F,B,b+1,A)
        else: v=tm[s];xx=0
        if v<bv: bv=v;bs=s;bx=xx
    seg=np.empty(m,np.int64);xf=np.zeros(m+1,np.int8);xf[m]=bx
    if bs<0: return 1e9,nd,xf
    for L in range(m-1,-1,-1): seg[L]=nd[LA[L,bs]];xf[L]=XA[L,bs];bs=PA[L,bs]
    return bv,seg,xf
@nb.njit(cache=True)
def fwdx(tab,p,ex,T):
    """exact timing with explicit exception flags ex[k] on the leg entering position k"""
    T[0]=0.0
    for k in range(1,len(p)):
        r=(tab[6] if ex[k] else tab[5])[p[k-1],p[k]];t=lk(tab,r,T[k-1]) if r>=0 else 1e9
        T[k]=t if t<1e8 else T[k-1]+PEN
    return T[len(p)-1]
@nb.njit(cache=True)
def bwdx(tab,p,ex,T,F,B,k1):
    """cost-to-go tables for positions n-1..k1"""
    n=len(p)
    for k in range(n): B[k]=T[k]-50*DG
    for g in range(G): F[n-1,g]=B[n-1]+g*DG
    for k in range(n-2,k1-1,-1):
        r=(tab[6] if ex[k+1] else tab[5])[p[k],p[k+1]]
        for g in range(G):
            t=B[k]+g*DG;e=lk(tab,r,max(t,0.0)) if r>=0 else 1e9
            F[k,g]=ev(F,B,k+1,e if e<1e8 else t+PEN)
def lns(tab,p,ex,rng,seconds,W=3000,K=8,mlo=20,mhi=60,k0=0,k1=None,tol=1e-9,verbose=None,pick=None,stats=None,temp=0.0,NX=5,big=0.0,Wbig=20000):
    import time
    n=len(p);k1=n-1 if k1 is None else k1;p=p.copy();ex=ex.copy();T=np.empty(n);F=np.empty((n,G));B=np.empty(n);cur=fwdx(tab,p,ex,T);bwdx(tab,p,ex,T,F,B,0);t0=time.time();it=0;acc=0;bst=(cur,p.copy(),ex.copy())
    while time.time()-t0<seconds:
        it+=1;m=int(rng.integers(mlo,mhi+1));a=int(rng.integers(max(k0-m//2,0),k1)) if pick is None else pick(rng,m)
        isbig=big>0 and rng.random()<big
        if isbig: m=int(rng.integers(60,121));a=int(rng.integers(max(k0-m//2,0),max(k1-m//2,1))) if pick is None else pick(rng,m)
        a=max(a,k0);b=min(a+m-1,k1);Wu=Wbig if isbig else W
        if b-a<4: continue
        nd=p[a:b+1];c=wmatrix(tab,nd,T[max(a-1,0)],T[min(b+1,n-1)],10,float(rng.uniform(0.1,0.6)));c=0.5*(np.minimum(c,c.T)+0.5*(c+c.T))
        pi,_=held_karp(c,250,0.08);Ew=int(ex[a:min(b+2,n)].sum())+max(NX-int(ex.sum()),0)
        v,seg,xf=wbeam(tab,p,a,b,T,F,B,Ew,0,Wu,K,pi,float(rng.uniform(0.5,1.2)),float(rng.choice([0.0,0.05,0.2])),int(rng.integers(1<<30)))
        if stats is not None: stats[0]+=W*K*(b-a+1)
        if Ew>=0 and ex.sum()>NX and v<1e8:   # surplus exceptions: accept a window that saves one
            if ex[:a].sum()+xf.sum()+ex[min(b+2,n):].sum()<ex.sum() and v<cur+6: cur=max(cur,v)
        thr=cur+tol-(temp*(1-(time.time()-t0)/seconds)*np.log(rng.random()+1e-12) if temp>0 else 0.0)
        if v>thr+0.02: continue
        q=p.copy();q[a:b+1]=seg;x=ex.copy();e=min(b+2,n);x[a:e]=xf[:e-a]
        if a==0: x[0]=0
        if np.array_equal(q,p) and np.array_equal(x,ex): continue
        T2=np.empty(n);v=fwdx(tab,q,x,T2)
        if v<=thr:
            if v<bst[0]-1e-9: bst=(v,q.copy(),x.copy())
            if v<cur-1e-7 and verbose: verbose(v,q,x,time.time()-t0,a,b)
            p,ex,T,cur=q,x,T2,v;acc+=1;bwdx(tab,p,ex,T,F,B,0)
    return bst[0],bst[1],bst[2],it,acc
