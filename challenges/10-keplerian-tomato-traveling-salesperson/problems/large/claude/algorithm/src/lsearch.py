"""Simulated annealing / large-neighbourhood search on the visiting order.
An ordering is evaluated exactly on the EA tables: legs that have no 100 m/s option must use an exception, the
S = NX-R spare exceptions are placed optimally by carrying S+1 arrival-time labels along the path."""
import numpy as np, numba as nb, math, os, time
PEN=12.0
class Flat:
    """all EA rows in one float32 vector"""
    def __init__(s,N): s.N=N;s.D=[];s.off=[];s.len=[];s.h=[];s.t0=[];s.rid=np.full((N,N),-1,np.int32);s.xid=np.full((N,N),-1,np.int32);s.p=0
    def add(s,f):
        z=dict(np.load(f)) if isinstance(f,str) else f;x=float(z['thr'])>100;o=z['out'];ok=(o<1e8).any(1)
        for q in np.where(ok)[0]:
            (s.xid if x else s.rid)[z['I'][q],z['J'][q]]=len(s.off);s.D.append(o[q]);s.off.append(s.p);s.len.append(o.shape[1]);s.h.append(float(z['hs']));s.t0.append(float(z['t0']));s.p+=o.shape[1]
        return s
    def dump(s,path):
        np.save(path+'_D.npy',np.concatenate(s.D));np.savez(path+'_idx.npz',off=np.array(s.off,np.int64),len=np.array(s.len,np.int64),h=np.array(s.h),t0=np.array(s.t0),rid=s.rid,xid=s.xid)
    def mapped(s,path):
        z=np.load(path+'_idx.npz');s.D=np.asarray(np.load(path+'_D.npy',mmap_mode='r'));s.off,s.len,s.h,s.t0,s.rid,s.xid=(z[k].copy() for k in('off','len','h','t0','rid','xid'));s.tab=(s.D,s.off,s.len,s.h,s.t0,s.rid,s.xid);return s
    def fin(s):
        s.D=np.concatenate(s.D);s.off=np.array(s.off,np.int64);s.len=np.array(s.len,np.int64);s.h=np.array(s.h);s.t0=np.array(s.t0);s.tab=(s.D,s.off,s.len,s.h,s.t0,s.rid,s.xid);return s
@nb.njit(cache=True,inline='always')
def lk(tab,r,t):
    D,off,ln,h_,t0_=tab[0],tab[1],tab[2],tab[3],tab[4]
    h=h_[r];x=(t-t0_[r])/h
    if x<0: return 1e9
    k=int(x)
    if k+1>=ln[r]: return 1e9
    o=off[r]+k;d0=D[o];d1=D[o+1]
    if d1>1e8: return 1e9
    f=x-k
    if d1-d0<=5.0*h: return t+d0+f*(d1-d0)      # EA(t)=t+duration, duration linear inside a branch
    return t+(1.0-f)*h+d1                       # wait for the next grid point (safe across a jump)
@nb.njit(cache=True,inline='always')
def step(tab,i,j,S,A,B):
    """advance labels A[0..S] over leg i->j into B; returns 1 if the leg needs an exception"""
    r=tab[5][i,j];x=tab[6][i,j]
    if r<0:
        for s in range(S+1):
            t=A[s];b=1e9
            if x>=0 and t<1e8: b=lk(tab,x,t)
            B[s]=b if b<1e8 else t+PEN
        return 1 if x>=0 else 0
    for s in range(S+1):
        t=A[s];b=lk(tab,r,t)
        if b>1e8: b=t+PEN
        if s>0:
            if x>=0:
                c=lk(tab,x,A[s-1])
                if c<b: b=c
            if B[s-1]<b: b=B[s-1]
        B[s]=b
    return 0
@nb.njit(cache=True)
def need(tab,i,j): return 1 if (tab[5][i,j]<0 and tab[6][i,j]>=0) else 0
@nb.njit(cache=True)
def full(tab,p,NX,T):
    n=len(p);R=0
    for k in range(1,n): R+=need(tab,p[k-1],p[k])
    S=max(NX-R,0)
    for s in range(6): T[0,s]=0.0
    for k in range(1,n): step(tab,p[k-1],p[k],S,T[k-1],T[k])
    return T[n-1,S]+PEN*max(R-NX,0),R,S
@nb.njit(cache=True)
def flags(tab,p,NX):
    """exception flags of the optimal spare placement"""
    n=len(p);T=np.zeros((n,6));v,R,S=full(tab,p,NX,T);ex=np.zeros(n,np.int8);s=S
    for k in range(n-1,0,-1):
        i=p[k-1];j=p[k];r=tab[5][i,j];x=tab[6][i,j]
        if r<0: ex[k]=1;continue
        while s>0 and T[k,s]>=T[k,s-1]-1e-12: s-=1
        b=lk(tab,r,T[k-1,s])
        if s>0 and x>=0:
            c=lk(tab,x,T[k-1,s-1])
            if c<b: ex[k]=1;s-=1
    return ex,v
@nb.njit(cache=True)
def anneal(tab,p,NX,cand,ncand,Ta,Tb,iters,seed,cut,Lmax):
    np.random.seed(seed);n=len(p);T=np.zeros((n,6));U=np.zeros((n,6));cur,R,S=full(tab,p,NX,T)
    best=cur;bp=p.copy();pos=np.empty(n,np.int64);acc=0;nev=0
    for k in range(n): pos[p[k]]=k
    old=np.empty(n,np.int64);buf=np.empty(n,np.int64)
    for it in range(iters):
        Tm=Ta*(Tb/Ta)**(it/iters);m=np.random.random()
        a=np.random.randint(n);A=p[a];c=cand[A,np.random.randint(ncand[A])];b=pos[c]
        if b==a: continue
        lo=0;hi=0
        if m<0.5:      # move a segment that starts (or ends) with c next to A
            L=1+int(np.random.random()**2*Lmax);rev=np.random.random()<0.3;aft=np.random.random()<0.6
            if np.random.random()<0.5: s0=b;s1=min(n-1,b+L-1)
            else: s1=b;s0=max(0,b-L+1)
            if s0<=a<=s1: continue
            L=s1-s0+1
            if a>s1:   # segment moves right
                e=a if aft else a-1
                if e==s1: continue
                lo=s0;hi=e;q=0
                for k in range(s1+1,e+1): buf[q]=p[k];q+=1
                for k in range(L): buf[q]=p[s1-k] if rev else p[s0+k];q+=1
            else:
                e=a+1 if aft else a
                if e==s0: continue
                lo=e;hi=s1;q=0
                for k in range(L): buf[q]=p[s1-k] if rev else p[s0+k];q+=1
                for k in range(e,s0): buf[q]=p[k];q+=1
        elif m<0.75:   # reversal making A,c adjacent
            if b>a: lo=a+1;hi=b
            else: lo=b;hi=a-1
            if hi-lo<1: continue
            for k in range(hi-lo+1): buf[k]=p[hi-k]
        elif m<0.87:   # swap c with the successor / predecessor of A
            d=a+1 if np.random.random()<0.5 else a-1
            if d<0 or d>=n or d==b: continue
            lo=min(b,d);hi=max(b,d)
            for k in range(lo,hi+1): buf[k-lo]=p[k]
            buf[0]=p[hi];buf[hi-lo]=p[lo]
        else:          # exchange two adjacent blocks (or-3opt)
            i0=a;i1=min(n,a+1+np.random.randint(1,Lmax*2));i2=min(n,i1+np.random.randint(1,Lmax*2))
            if i2<=i1: continue
            lo=i0;hi=i2-1;q=0
            for k in range(i1,i2): buf[q]=p[k];q+=1
            for k in range(i0,i1): buf[q]=p[k];q+=1
        # change of required exceptions on the touched legs
        dR=0;w=hi-lo+1
        for k in range(max(lo,1),min(hi+1,n-1)+1): dR-=need(tab,p[k-1],p[k])
        for k in range(w): old[k]=p[lo+k];p[lo+k]=buf[k]
        for k in range(max(lo,1),min(hi+1,n-1)+1): dR+=need(tab,p[k-1],p[k])
        nev+=1
        thr=cur-Tm*math.log(np.random.random()+1e-300);ok=True;R2=R+dR;S2=max(NX-R2,0);st=max(lo,1);merged=False
        if R2>NX: ok=False
        else:
            if S2>S: st=1
            if st==1:
                for s in range(6): U[0,s]=0.0
            k=st
            while k<n:
                step(tab,p[k-1],p[k],S2,T[k-1] if k==st and st>1 else U[k-1],U[k])
                dl=U[k,S2]-T[k,S] if S2<=S else 0.0
                if dl>thr-cur+cut: ok=False;break
                if k>hi and S2==S:
                    same=True
                    for s in range(S+1):
                        if abs(U[k,s]-T[k,s])>1e-10: same=False;break
                    if same: merged=True;break
                k+=1
            if ok:
                v=cur if merged else U[n-1,S2]
                if v>thr: ok=False
        if not ok:
            for k in range(w): p[lo+k]=old[k]
            continue
        e=k if merged else n
        for q in range(st,e):
            for s in range(S2+1): T[q,s]=U[q,s]
        for k in range(lo,hi+1): pos[p[k]]=k
        cur=v;R=R2;S=S2;acc+=1
        if cur<best-1e-9: best=cur;bp[:]=p
    return best,bp,cur,acc,nev
