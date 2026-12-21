"""Annealing for long paths.  F[k](t) = finish time if we are at p[k] at time t and keep the rest of the path;
it is tabulated around the current schedule and used to screen moves; every accepted move is evaluated exactly."""
import numpy as np, numba as nb, math
from lsearch import lk,PEN
G=176;DG=0.01;GL=50     # grid: T_k-0.5 ... T_k+1.25
@nb.njit(cache=True,inline='always')
def adv(tab,i,j,t,si,sj):
    """arrival over leg i->j; (si,sj) is the leg that owns the spare exception"""
    r=tab[5][i,j];x=tab[6][i,j];b=1e9
    if r>=0: b=lk(tab,r,t)
    if x>=0 and (r<0 or (i==si and j==sj)):
        c=lk(tab,x,t)
        if c<b: b=c
    return b if b<1e8 else t+PEN
@nb.njit(cache=True)
def forward(tab,p,si,sj,T,k0=1):
    if k0<=1: T[0]=0.0;k0=1
    for k in range(k0,len(p)): T[k]=adv(tab,p[k-1],p[k],T[k-1],si,sj)
    return T[len(p)-1]
@nb.njit(cache=True,inline='always')
def ev(F,B,k,t):
    x=(t-B[k])/DG
    if x<=0: return F[k,0]+0.3*(t-B[k])
    if x>=G-1: return F[k,G-1]+(t-B[k]-(G-1)*DG)
    q=int(x);f=x-q
    return F[k,q]*(1-f)+F[k,q+1]*f
@nb.njit(cache=True)
def backward(tab,p,si,sj,T,F,B):
    n=len(p)
    for k in range(n): B[k]=T[k]-GL*DG
    for g in range(G): F[n-1,g]=B[n-1]+g*DG
    for k in range(n-2,-1,-1):
        for g in range(G):
            t=B[k]+g*DG
            F[k,g]=ev(F,B,k+1,adv(tab,p[k],p[k+1],t,si,sj)) if t>=0 else F[k,0]
        if B[k]<0:
            g0=int(-B[k]/DG)+1
            for g in range(min(g0,G)): F[k,g]=F[k,min(g0,G-1)]
@nb.njit(cache=True)
def nreq(tab,p):
    R=0
    for k in range(1,len(p)): R+=tab[5][p[k-1],p[k]]<0
    return R
@nb.njit(cache=True)
def best_spare(tab,p,NX):
    """exact best position of one spare exception (two-label pass)"""
    n=len(p);A=0.0;Bv=1e9;c0=-1;Ck=np.full(n,-1,np.int64);cb=-1
    if nreq(tab,p)>=NX: return -1,-1
    for k in range(1,n):
        i=p[k-1];j=p[k];b0=adv(tab,i,j,A,-1,-1);b1=adv(tab,i,j,Bv,-1,-1) if Bv<1e8 else 1e9
        if tab[5][i,j]>=0 and tab[6][i,j]>=0:
            c=lk(tab,tab[6][i,j],A)
            if c<b1 and c<b0: b1=c;cb=k
        A=b0;Bv=b1
    if cb<0 or Bv>=A: return -1,-1
    return p[cb-1],p[cb]
@nb.njit(cache=True)
def anneal_big(tab,p,si,sj,cand,ncand,Ta,Tb,iters,seed,Lmax,k0,k1,refresh,margin):
    """moves touch only positions k0..k1"""
    np.random.seed(seed);n=len(p);T=np.empty(n);F=np.empty((n,G));B=np.empty(n);U=np.empty(n)
    cur=forward(tab,p,si,sj,T);backward(tab,p,si,sj,T,F,B);best=cur;bp=p.copy();pos=np.full(len(ncand),-1,np.int64)
    for k in range(n): pos[p[k]]=k
    buf=np.empty(n,np.int64);old=np.empty(n,np.int64);acc=0;nex=0;since=0;nev=0
    for it in range(iters):
        if it&1023==0: Tm=Ta*(Tb/Ta)**(it/iters)
        if since>=refresh: backward(tab,p,si,sj,T,F,B);since=0
        a=np.random.randint(k0,k1+1);A=p[a];c=cand[A,np.random.randint(ncand[A])] if ncand[A]>0 else A;b=pos[c];m=np.random.random()
        if b<0 or b==a or b<k0 or b>k1: continue
        if m<0.55:
            L=1+int(np.random.random()**2*Lmax);rev=np.random.random()<0.35;aft=np.random.random()<0.6
            if np.random.random()<0.5: s0=b;s1=min(k1,b+L-1)
            else: s1=b;s0=max(k0,b-L+1)
            if s0<=a<=s1: continue
            L=s1-s0+1
            if a>s1:
                e=a if aft else a-1
                if e==s1: continue
                lo=s0;hi=e
                if hi-lo>400: continue
                q=0
                for k in range(s1+1,e+1): buf[q]=p[k];q+=1
                for k in range(L): buf[q]=p[s1-k] if rev else p[s0+k];q+=1
            else:
                e=a+1 if aft else a
                if e==s0: continue
                lo=e;hi=s1
                if hi-lo>400: continue
                q=0
                for k in range(L): buf[q]=p[s1-k] if rev else p[s0+k];q+=1
                for k in range(e,s0): buf[q]=p[k];q+=1
        elif m<0.75:
            if b>a: lo=a+1;hi=b
            else: lo=b;hi=a-1
            if hi-lo<1 or hi-lo>150: continue
            for k in range(hi-lo+1): buf[k]=p[hi-k]
        elif m<0.87:
            d=a+1 if np.random.random()<0.5 else a-1
            if d<k0 or d>k1 or d==b: continue
            lo=min(b,d);hi=max(b,d)
            if hi-lo>400: continue
            for k in range(lo,hi+1): buf[k-lo]=p[k]
            buf[0]=p[hi];buf[hi-lo]=p[lo]
        else:
            # or-3opt: bring the block starting at c right after A, moving what was between behind it
            i1=0
            if b>a+1:
                lo=a+1;e=min(k1,b+np.random.randint(0,Lmax*3));hi=e;q=0
                if hi-lo>400: continue
                for k in range(b,e+1): buf[q]=p[k];q+=1
                for k in range(a+1,b): buf[q]=p[k];q+=1
            else:
                lo=a;e=min(k1,a+1+np.random.randint(1,Lmax*3));i1=a+1+np.random.randint(0,max(1,e-a));hi=e;q=0
                if i1>e: continue
                for k in range(i1,e+1): buf[q]=p[k];q+=1
                for k in range(a,i1): buf[q]=p[k];q+=1
        w=hi-lo+1;nev+=1
        lim=-Tm*math.log(np.random.random()+1e-300)
        # quick estimate: new arrival times inside the window, then cost-to-go
        pr=p[lo-1] if lo>0 else -1;t=T[lo-1] if lo>0 else 0.0;ok=True;hor=T[min(hi+1,n-1)]+1.3+lim
        for k in range(w):
            j=buf[k]
            if pr>=0:
                if tab[5][pr,j]<0 and not (tab[5][p[lo+k-1] if lo+k>0 else 0,p[lo+k]]<0 and tab[6][pr,j]>=0): ok=False;break
                t=adv(tab,pr,j,t,si,sj)
                if t>hor: ok=False;break
            pr=j
        if not ok: continue
        if hi+1<n:
            j=p[hi+1]
            if tab[5][pr,j]<0 and not (tab[5][p[hi],j]<0 and tab[6][pr,j]>=0): continue
            t=adv(tab,pr,j,t,si,sj);est=ev(F,B,hi+1,t)-ev(F,B,hi+1,T[hi+1])
        else: est=t-T[n-1]
        if est>lim+margin: continue
        nex+=1
        for k in range(w): old[k]=p[lo+k];p[lo+k]=buf[k]
        s=max(lo,1);U[s-1]=T[s-1] if s>1 else 0.0;k=s;mg=False
        while k<n:
            U[k]=adv(tab,p[k-1],p[k],U[k-1],si,sj)
            if k>hi and abs(U[k]-T[k])<1e-10: mg=True;break
            if k>hi and U[k]-T[k]>lim+2.5: break
            k+=1
        v=cur if mg else (U[n-1] if k==n else 1e9)
        if v-cur>lim:
            for q in range(w): p[lo+q]=old[q]
            continue
        for q in range(s,min(k,n-1)+1): T[q]=U[q]
        for q in range(lo,hi+1): pos[p[q]]=q
        cur=v;acc+=1;since+=1
        if cur<best-1e-9: best=cur;bp[:]=p
    return best,bp,cur,acc,nex,nev
