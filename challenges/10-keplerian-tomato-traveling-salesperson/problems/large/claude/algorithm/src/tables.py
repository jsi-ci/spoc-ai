"""Earliest-arrival functions.  For an ordered pair (i,j), threshold thr and departure time t1
   g(t1)  = first arrival time t2 with dv(t1,t2)<=thr
   EA(t)  = min_{t1>=t} g(t1)       (waiting is free, so EA is non-decreasing: FIFO)
EA is stored on a uniform grid as float32 "duration" EA(t_k)-t_k."""
from kernel import *
INF32=np.float32(1e9)

@nb.njit(cache=True,fastmath=FM,error_model='numpy')
def _row(e1,h,E2,q0,m0,m1,hs,n0,out):
    r1x,r1y,r1z,v1x,v1y,v1z=e1[0],e1[1],e1[2],e1[3],e1[4],e1[5]
    h0,h1,h2=h[0],h[1],h[2]
    X=E2[0,q0+m0:q0+m1];Y=E2[1,q0+m0:q0+m1];Z=E2[2,q0+m0:q0+m1];U=E2[3,q0+m0:q0+m1];V=E2[4,q0+m0:q0+m1];W=E2[5,q0+m0:q0+m1]
    T0=m0*hs*DAY;dT=hs*DAY
    for m in range(m1-m0):
        out[m]=dv_near(r1x,r1y,r1z,v1x,v1y,v1z,h0,h1,h2,X[m],Y[m],Z[m],U[m],V[m],W[m],T0+m*dT,n0)

@nb.njit(cache=True,fastmath=FM,error_model='numpy')
def _row0(e1,h,E2,q0,m0,m1,hs,n0,out):
    r1x,r1y,r1z,v1x,v1y,v1z=e1[0],e1[1],e1[2],e1[3],e1[4],e1[5]
    h0,h1,h2=h[0],h[1],h[2]
    X=E2[0,q0+m0:q0+m1];Y=E2[1,q0+m0:q0+m1];Z=E2[2,q0+m0:q0+m1];U=E2[3,q0+m0:q0+m1];V=E2[4,q0+m0:q0+m1];W=E2[5,q0+m0:q0+m1]
    T0=m0*hs*DAY;dT=hs*DAY
    for m in range(m1-m0):
        out[m]=dv_zero(r1x,r1y,r1z,v1x,v1y,v1z,h0,h1,h2,X[m],Y[m],Z[m],U[m],V[m],W[m],T0+m*dT,n0)

@nb.njit(cache=True,error_model='numpy')
def dvn(C,i,j,e1,t1,t2,mode=0):
    e2=eph(C,j,t2)
    if mode: return dv_zero(e1[0],e1[1],e1[2],e1[3],e1[4],e1[5],C[i,11],C[i,12],C[i,13],e2[0],e2[1],e2[2],e2[3],e2[4],e2[5],(t2-t1)*DAY,0.0)
    return dv_near(e1[0],e1[1],e1[2],e1[3],e1[4],e1[5],C[i,11],C[i,12],C[i,13],e2[0],e2[1],e2[2],e2[3],e2[4],e2[5],(t2-t1)*DAY,C[i,2]/DAY)

@nb.njit(cache=True,error_model='numpy')
def dvc(C,i,j,e1,t1,t2,mode=0):
    T=(t2-t1)
    return dv_full(e1,eph(C,j,t2),T*DAY,0 if mode else int(T*C[i,2]/(2*PI))+1,False,C[i,11],C[i,12],C[i,13])

@nb.njit(cache=True,error_model='numpy')
def refine(C,i,j,e1,t1,lo,hi,flo,fhi,thr,tol,mode=0):
    """root of dv(t1,t2)=thr in [lo,hi], dv(lo)>thr>=dv(hi); returns the feasible side"""
    side=0
    for it in range(40):
        if hi-lo<tol: break
        if flo<1e4: m=hi-(thr-fhi)*(hi-lo)/((flo-thr)+(thr-fhi)+1e-300)
        else: m=0.5*(lo+hi)
        if it%4==3: m=0.5*(lo+hi)
        m=min(max(m,lo+0.02*(hi-lo)),hi-0.02*(hi-lo))
        f=dvc(C,i,j,e1,t1,m,mode)
        if f<=thr: hi=m;fhi=f
        else: lo=m;flo=f
    return hi

@nb.njit(cache=True,error_model='numpy')
def gmin_local(C,i,j,e1,t1,a,b,thr,mode=0):
    """golden-section minimum of dv over t2 in [a,b]"""
    gr=0.6180339887498949
    c=b-gr*(b-a);d=a+gr*(b-a);fc=dvn(C,i,j,e1,t1,c,mode);fd=dvn(C,i,j,e1,t1,d,mode)
    for _ in range(18):
        if fc<fd: b=d;d=c;fd=fc;c=b-gr*(b-a);fc=dvn(C,i,j,e1,t1,c,mode)
        else: a=c;c=d;fc=fd;d=a+gr*(b-a);fd=dvn(C,i,j,e1,t1,d,mode)
        if min(fc,fd)<=thr: break
    return (c,fc) if fc<fd else (d,fd)

@nb.njit(cache=True,error_model='numpy',nogil=True)
def build_pair(C,i,j,E1,E2,t0,hs,n,mmax,thr,mintof,out,tol,mode=0):
    """out[k]=EA(t0+k*hs)-(t0+k*hs), k<n ; E tables must cover n+mmax+1 samples"""
    B=16;buf=np.empty(B);e1a=np.empty(6);hv=C[i,11:14].copy();n0=C[i,2]/DAY
    big=1e9;S=big
    for k in range(n-1,-1,-1):
        t1=t0+k*hs
        for c in range(6): e1a[c]=E1[c,k]
        e1=(e1a[0],e1a[1],e1a[2],e1a[3],e1a[4],e1a[5])
        # no need to look later than the current suffix minimum
        mm=mmax if S>=big else min(mmax,int((S-t1)/hs)+2)
        fprev=dvc(C,i,j,e1,t1,t1+mintof,mode);tprev=t1+mintof;g=big
        if fprev<=thr: g=tprev
        else:
            fpp=1e5;tpp=tprev;m=1
            while m*hs<=mintof: m+=1
            while m<=mm and g>=big:
                m2=min(m+B,mm+1)
                if mode: _row0(e1a,hv,E2,k,m,m2,hs,n0,buf)
                else: _row(e1a,hv,E2,k,m,m2,hs,n0,buf)
                for q in range(m2-m):
                    f=buf[q];t2=t1+(m+q)*hs
                    if fprev<fpp and fprev<=f and fprev<thr*1.35+5 and fprev>thr and f>thr:
                        # possible hidden dip around tprev
                        tm,fm=gmin_local(C,i,j,e1,t1,tpp,t2,thr,mode)
                        if fm<=thr and dvc(C,i,j,e1,t1,tm,mode)<=thr:
                            lo=tpp if tm<=tprev else tprev; flo=fpp if tm<=tprev else fprev
                            g=refine(C,i,j,e1,t1,lo,tm,flo,fm,thr,tol,mode);break
                    if f<=thr and dvc(C,i,j,e1,t1,t2,mode)>thr: f=1e5
                    if f<=thr:
                        g=refine(C,i,j,e1,t1,tprev,t2,fprev,f,thr,tol,mode);break
                    fpp=fprev;tpp=tprev;fprev=f;tprev=t2
                m=m2
        if g<S: S=g
        out[k]=S-t1 if S<big else 1e9

@nb.njit(cache=True,parallel=True,error_model='numpy')
def build_many(C,I,J,ei,tab,t0,hs,n,mmax,thr,mintof,out,tol,mode=0):
    """tab[ei[obj]] = ephemeris table on grid t0+k*hs (n+mmax+2 samples)"""
    for p in nb.prange(len(I)):
        build_pair(C,I[p],J[p],tab[ei[I[p]]],tab[ei[J[p]]],t0,hs,n,mmax,thr,mintof,out[p],tol,mode)

# ---- exception legs (600 m/s): robust scalar solver ----------------------------------------------------------
@nb.njit(cache=True,error_model='numpy',nogil=True)
def build_pair_x(C,i,j,t0,hs,n,htof,mmax,thr,mintof,out,tol,maxM):
    big=1e9;S=big
    for k in range(n-1,-1,-1):
        t1=t0+k*hs;e1=eph(C,i,t1)
        mm=mmax if S>=big else min(mmax,int((S-t1)/htof)+2)
        g=big;fp=1e9;tp=t1+mintof
        for m in range(0,mm+1):
            t2=t1+max(mintof,m*htof)
            f=dv_full(e1,eph(C,j,t2),(t2-t1)*DAY,maxM,False,C[i,11],C[i,12],C[i,13])
            if f<=thr:
                if m==0: g=t2
                else:
                    lo=tp;hi=t2
                    while hi-lo>tol:
                        md=0.5*(lo+hi)
                        if dv_full(e1,eph(C,j,md),(md-t1)*DAY,maxM,False,C[i,11],C[i,12],C[i,13])<=thr: hi=md
                        else: lo=md
                    g=hi
                break
            fp=f;tp=t2
        if g<S: S=g
        out[k]=S-t1 if S<big else 1e9
@nb.njit(cache=True,parallel=True,error_model='numpy')
def build_many_x(C,I,J,t0,hs,n,htof,mmax,thr,mintof,out,tol,maxM):
    for p in nb.prange(len(I)):
        build_pair_x(C,I[p],J[p],t0,hs,n,htof,mmax,thr,mintof,out[p],tol,maxM)

@nb.njit(cache=True,error_model='numpy',inline='always')
def look(row,t,t0,hs):
    """EA(t) from a duration row by linear interpolation inside a branch; conservative across jumps"""
    x=(t-t0)/hs
    k=int(x)
    if k<0 or k+1>=len(row): return 1e9
    a=float(row[k])+k*hs;b=float(row[k+1])+(k+1)*hs
    if b>1e8: return 1e9 if a>1e8 else 1e9
    if b-a<=6*hs: return t0+a+(x-k)*(b-a)
    return t0+b
def angle(C):
    H=C[:,11:14];return np.degrees(np.arccos(np.clip(H@H.T,-1,1)))

# ---- exact schedule -------------------------------------------------------------------------------------------
@nb.njit(cache=True,error_model='numpy')
def g_exact(C,i,j,t1,lo,hi,n,thr,mintof,maxM):
    """first strictly feasible arrival in [lo,hi] for departure t1 (n-step scan + bisection to 1e-11 d)"""
    e1=eph(C,i,t1);lo=max(lo,t1+mintof)
    if hi<=lo: return 1e9
    p=lo
    for q in range(n+1):
        t2=lo+(hi-lo)*q/n
        if dv_full(e1,eph(C,j,t2),(t2-t1)*DAY,maxM,False,C[i,11],C[i,12],C[i,13])<=thr:
            if q==0: return t2
            a=p;b=t2
            while b-a>1e-11:
                m=0.5*(a+b)
                if m<=a or m>=b: break
                if dv_full(e1,eph(C,j,m),(m-t1)*DAY,maxM,False,C[i,11],C[i,12],C[i,13])<=thr: b=m
                else: a=m
            return b
        p=t2
    return 1e9
@nb.njit(cache=True,error_model='numpy')
def ea_exact(C,i,j,t,est,w,thr,mintof,maxM,dt):
    """earliest arrival from i (available at t) to j, searched in [est-w,est+w]; returns (t1,t2)"""
    hi=est+w;best=1e9;bt=t;t1=t
    while t1<hi-mintof:
        g=g_exact(C,i,j,t1,est-w,min(hi,best),24,thr,mintof,maxM)
        if g<best: best=g;bt=t1
        t1+=dt
    if best>1e8: return bt,best
    d=dt
    for lev in range(26):
        d*=0.5
        for s in (-1.0,1.0):
            c=bt+s*d
            if c<t: c=t
            g=g_exact(C,i,j,c,best-4*d-1e-9,best,8,thr,mintof,maxM)
            if g<best: best=g;bt=c
    return bt,best
