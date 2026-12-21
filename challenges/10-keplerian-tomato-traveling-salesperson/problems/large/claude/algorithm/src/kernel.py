"""Fast orbital kernel for the KTTSP (numba).  All times in days, lengths in m, speeds in m/s."""
import numpy as np, numba as nb, math, os
MU = 4.904869500000000e12
DAY = 86400.0
PI = math.pi
FM = {'nnan','ninf','nsz','arcp','contract','afn','reassoc'}

def load_instance(path):
    rows=[];hdr=None
    for l in open(path):
        l=l.strip()
        if not l or l[0]=='c': continue
        if l.startswith('p '): hdr=list(map(float,l.split()[2:])); continue
        rows.append(list(map(float,l.split())))
    return np.array(rows),dict(t0=hdr[0],min_tof=hdr[1],max_time=hdr[2],dv=hdr[3],dvx=hdr[4],nx=int(hdr[5]))

def prep(el):
    """per-object constants: a,e,n[rad/day],M0, P(3), Q(3)*sqrt(1-e^2), sqrt(mu a), h unit(3)"""
    n=len(el); C=np.zeros((n,16))
    for i,(a,e,inc,W,w,M) in enumerate(el):
        cW,sW,cw,sw,ci,si=math.cos(W),math.sin(W),math.cos(w),math.sin(w),math.cos(inc),math.sin(inc)
        P=np.array([cW*cw-sW*sw*ci, sW*cw+cW*sw*ci, sw*si]); Q=np.array([-cW*sw-sW*cw*ci,-sW*sw+cW*cw*ci,cw*si])
        b=math.sqrt(1-e*e)
        C[i,0]=a;C[i,1]=e;C[i,2]=math.sqrt(MU/a**3)*DAY;C[i,3]=M
        C[i,4:7]=P;C[i,7:10]=Q*b;C[i,10]=math.sqrt(MU*a);C[i,11:14]=np.cross(P,Q)
    return C

@nb.njit(cache=True,error_model='numpy',inline='always')
def eph(C,i,t):
    e=C[i,1];M=C[i,3]+C[i,2]*t
    M-=2*PI*math.floor(M/(2*PI))
    E=M+e*math.sin(M)
    for _ in range(4):
        s=math.sin(E);c=math.cos(E)
        d=(E-e*s-M)/(1-e*c); E-=d
        if abs(d)<1e-14: break
    s=math.sin(E);c=math.cos(E)
    a=C[i,0];x=a*(c-e);y=a*s
    k=C[i,10]/(a*(1-e*c)); vx=-k*s; vy=k*c
    return (x*C[i,4]+y*C[i,7],x*C[i,5]+y*C[i,8],x*C[i,6]+y*C[i,9],
            vx*C[i,4]+vy*C[i,7],vx*C[i,5]+vy*C[i,8],vx*C[i,6]+vy*C[i,9])

@nb.njit(cache=True,error_model='numpy')
def eph_table(C,ids,t0,h,n):
    """SoA table [obj,6,time]"""
    out=np.empty((len(ids),6,n))
    for k in range(len(ids)):
        for q in range(n):
            r=eph(C,ids[k],t0+q*h)
            for c in range(6): out[k,c,q]=r[c]
    return out

# branch-free acos (fdlibm rational approximation) -> SIMD friendly
@nb.njit(cache=True,fastmath=FM,error_model='numpy',inline='always')
def acos_(x):
    ax=abs(x)
    big=ax>0.5
    z=0.5*(1.0-ax) if big else ax*ax
    p=z*(1.66666666666666657415e-01+z*(-3.25565818622400915405e-01+z*(2.01212532134862925881e-01+z*(-4.00555345006794114027e-02+z*(7.91534994289814532176e-04+z*3.47933107596021167570e-05)))))
    q=1.0+z*(-2.40339491173441421878e+00+z*(2.02094576023350569471e+00+z*(-6.88283971605453293030e-01+z*7.70381505559019352791e-02)))
    r=p/q
    s=math.sqrt(z) if big else ax
    a=s+s*r                     # asin(s)
    ac=2.0*a if big else 0.5*PI-a  # acos(|x|)
    return ac if x>=0 else PI-ac

@nb.njit(cache=True,fastmath=FM,error_model='numpy',inline='always')
def _step(x,lam,lam2,lam3,lam5,M,TT):
    """one Householder (order 4) step on Izzo's time equation; manually unrolled by the caller for SIMD"""
    u=1-x*x; y=math.sqrt(1-lam2*u); iu=1.0/u; iy=1.0/y; iy2=iy*iy
    psi=acos_(min(1.0,max(-1.0,x*y+lam*u)))
    t=((psi+M*PI)*math.sqrt(iu)-x+lam*y)*iu
    d1=(3*t*x-2+2*lam3*x*iy)*iu
    d2=(3*t+5*x*d1+2*(1-lam2)*lam3*iy*iy2)*iu
    d3=(7*x*d2+8*d1-6*(1-lam2)*lam5*x*iy*iy2*iy2)*iu
    f=t-TT; d12=d1*d1
    st=f*(d12-0.5*f*d2)/(d1*(d12-f*d2)+d3*f*f*0.16666666666666666)
    st=min(0.3,max(-0.3,st))
    return min(0.98,max(-0.98,x-st)),max(abs(st),abs(f)*0.05)

@nb.njit(cache=True,fastmath=FM,error_model='numpy',inline='always')
def dv_near(r1x,r1y,r1z,v1x,v1y,v1z,hx,hy,hz,r2x,r2y,r2z,v2x,v2y,v2z,T,n0):
    """Total dv of the Lambert arc whose revolution count is the one nearest to the coasting angle n0*T
    (n0 [rad/s], T [s]).  Transfer direction follows h (departure orbit normal)."""
    R1=math.sqrt(r1x*r1x+r1y*r1y+r1z*r1z);R2=math.sqrt(r2x*r2x+r2y*r2y+r2z*r2z)
    iR1=1.0/R1;iR2=1.0/R2
    dx=r2x-r1x;dy=r2y-r1y;dz=r2z-r1z
    c=math.sqrt(dx*dx+dy*dy+dz*dz)+1e-3
    s=0.5*(R1+R2+c)
    cx=r1y*r2z-r1z*r2y;cy=r1z*r2x-r1x*r2z;cz=r1x*r2y-r1y*r2x
    cn=math.sqrt(cx*cx+cy*cy+cz*cz)+1e-3
    pro=cx*hx+cy*hy+cz*hz>=0
    sg=1.0 if pro else -1.0
    ct=(r1x*r2x+r1y*r2y+r1z*r2z)*iR1*iR2
    ct=min(1.0,max(-1.0,ct))
    th=acos_(ct); th=th if pro else 2*PI-th
    M=math.floor((n0*T-th)/(2*PI)+0.5); M=max(M,0.0)
    lam2=max(1.0-c/s,0.0);lam=sg*math.sqrt(lam2);lam3=lam*lam2;lam5=lam3*lam2
    TT=math.sqrt(2*MU/(s*s*s))*T
    # circular-orbit guess  x=cos(pi/4+th/4)
    ch=sg*math.sqrt(max(0.5*(1+ct),0.0))
    x=(math.sqrt(max(0.5*(1+ch),0.0))-math.sqrt(max(0.5*(1-ch),0.0)))*0.7071067811865476
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    y=math.sqrt(1-lam2*(1-x*x))
    g=math.sqrt(MU*s*0.5); rho=(R1-R2)/c; sig=math.sqrt(max(1-rho*rho,0.0))
    a1=lam*y-x;a2=rho*(lam*y+x)
    vr1=g*(a1-a2)*iR1; vr2=-g*(a1+a2)*iR2
    vt=g*sig*(y+lam*x); vt1=vt*iR1; vt2=vt*iR2
    # tangential unit vectors: ih x ir
    k=sg/cn; ux=cx*k;uy=cy*k;uz=cz*k
    p1x=r1x*iR1;p1y=r1y*iR1;p1z=r1z*iR1;p2x=r2x*iR2;p2y=r2y*iR2;p2z=r2z*iR2
    ax=vr1*p1x+vt1*(uy*p1z-uz*p1y)-v1x; ay=vr1*p1y+vt1*(uz*p1x-ux*p1z)-v1y; az=vr1*p1z+vt1*(ux*p1y-uy*p1x)-v1z
    bx=vr2*p2x+vt2*(uy*p2z-uz*p2y)-v2x; by=vr2*p2y+vt2*(uz*p2x-ux*p2z)-v2y; bz=vr2*p2z+vt2*(ux*p2y-uy*p2x)-v2z
    dv=math.sqrt(ax*ax+ay*ay+az*az)+math.sqrt(bx*bx+by*by+bz*bz)
    return dv if err<1e-4 else 1e5

@nb.njit(cache=True,fastmath=FM,error_model='numpy',inline='always')
def dv_zero(r1x,r1y,r1z,v1x,v1y,v1z,hx,hy,hz,r2x,r2y,r2z,v2x,v2y,v2z,T,n0):
    """Total dv of the zero-revolution Lambert arc (used for the 600 m/s exception legs)."""
    R1=math.sqrt(r1x*r1x+r1y*r1y+r1z*r1z);R2=math.sqrt(r2x*r2x+r2y*r2y+r2z*r2z)
    iR1=1.0/R1;iR2=1.0/R2
    dx=r2x-r1x;dy=r2y-r1y;dz=r2z-r1z
    c=math.sqrt(dx*dx+dy*dy+dz*dz)+1e-3
    s=0.5*(R1+R2+c)
    cx=r1y*r2z-r1z*r2y;cy=r1z*r2x-r1x*r2z;cz=r1x*r2y-r1y*r2x
    cn=math.sqrt(cx*cx+cy*cy+cz*cz)+1e-3
    pro=cx*hx+cy*hy+cz*hz>=0
    sg=1.0 if pro else -1.0
    ct=(r1x*r2x+r1y*r2y+r1z*r2z)*iR1*iR2
    ct=min(1.0,max(-1.0,ct)); M=0.0
    lam2=max(1.0-c/s,0.0);lam=sg*math.sqrt(lam2);lam3=lam*lam2;lam5=lam3*lam2
    TT=math.sqrt(2*MU/(s*s*s))*T
    T00=acos_(lam)+lam*math.sqrt(max(1-lam2,0.0)); T1=0.6666666666666666*(1-lam3)
    xl=-(TT-T00)/(TT-T00+4); xr=0.9*(T00-TT)/(T00-T1)
    x=xl if TT>=T00 else min(xr,0.95)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    x,err=_step(x,lam,lam2,lam3,lam5,M,TT)
    y=math.sqrt(1-lam2*(1-x*x))
    g=math.sqrt(MU*s*0.5); rho=(R1-R2)/c; sig=math.sqrt(max(1-rho*rho,0.0))
    a1=lam*y-x;a2=rho*(lam*y+x)
    vr1=g*(a1-a2)*iR1; vr2=-g*(a1+a2)*iR2
    vt=g*sig*(y+lam*x); vt1=vt*iR1; vt2=vt*iR2
    # tangential unit vectors: ih x ir
    k=sg/cn; ux=cx*k;uy=cy*k;uz=cz*k
    p1x=r1x*iR1;p1y=r1y*iR1;p1z=r1z*iR1;p2x=r2x*iR2;p2y=r2y*iR2;p2z=r2z*iR2
    ax=vr1*p1x+vt1*(uy*p1z-uz*p1y)-v1x; ay=vr1*p1y+vt1*(uz*p1x-ux*p1z)-v1y; az=vr1*p1z+vt1*(ux*p1y-uy*p1x)-v1z
    bx=vr2*p2x+vt2*(uy*p2z-uz*p2y)-v2x; by=vr2*p2y+vt2*(uz*p2x-ux*p2z)-v2y; bz=vr2*p2z+vt2*(ux*p2y-uy*p2x)-v2z
    dv=math.sqrt(ax*ax+ay*ay+az*az)+math.sqrt(bx*bx+by*by+bz*bz)
    return dv if err<1e-4 else 1e5

# ---------- robust scalar solver (all revolutions, both directions), same definition as the official code ---------
@nb.njit(cache=True,error_model='numpy')
def _tof(x,lam,M):
    lam2=lam*lam;u=1-x*x;y=math.sqrt(1-lam2*u)
    if abs(x-1)<0.01:   # series near the parabola (Battin)
        eta=y-lam*x;S1=0.5*(1-lam-x*eta)
        Q=1.0;Cj=1.0
        for j in range(200):
            Cj*=(3+j)*(1+j)/(2.5+j)*S1/(j+1);Q+=Cj
            if abs(Cj)<1e-13: break
        Q*=4.0/3.0
        return (eta**3*Q+4*lam*eta)/2 + (M*PI/abs(u)**1.5 if M>0 else 0.0)
    if u>0: psi=math.acos(min(1.0,max(-1.0,x*y+lam*u)))
    else:
        psi=math.log((y-x*lam)*math.sqrt(-u)+x*y+lam*u)
    return ((psi+M*PI)/math.sqrt(abs(u))-x+lam*y)/u
@nb.njit(cache=True,error_model='numpy')
def _hh(T,x,lam,M,itmax=15,eps=1e-13):
    lam2=lam*lam;lam3=lam2*lam;lam5=lam3*lam2
    for it in range(itmax):
        t=_tof(x,lam,M);u=1-x*x;y=math.sqrt(1-lam2*u)
        d1=(3*t*x-2+2*lam3*x/y)/u;d2=(3*t+5*x*d1+2*(1-lam2)*lam3/y**3)/u;d3=(7*x*d2+8*d1-6*(1-lam2)*lam5*x/y**5)/u
        f=t-T;xn=x-f*(d1*d1-f*d2/2)/(d1*(d1*d1-f*d2)+d3*f*f/6)
        if not (xn>-1): xn=0.5*(x-1)
        e=abs(xn-x);x=xn
        if e<eps: break
    return x
@nb.njit(cache=True,error_model='numpy')
def dv_full(r1,r2,tof_s,maxM=20,both=True,hx=0.0,hy=0.0,hz=0.0):
    r1x,r1y,r1z,v1x,v1y,v1z=r1;r2x,r2y,r2z,v2x,v2y,v2z=r2
    R1=math.sqrt(r1x*r1x+r1y*r1y+r1z*r1z);R2=math.sqrt(r2x*r2x+r2y*r2y+r2z*r2z)
    c=math.sqrt((r2x-r1x)**2+(r2y-r1y)**2+(r2z-r1z)**2);s=0.5*(R1+R2+c)
    cx=r1y*r2z-r1z*r2y;cy=r1z*r2x-r1x*r2z;cz=r1x*r2y-r1y*r2x;cn=math.sqrt(cx*cx+cy*cy+cz*cz)
    if cn==0: return 1e9
    lam2=1-c/s;best=1e9;T=math.sqrt(2*MU/s**3)*tof_s
    g=math.sqrt(MU*s/2);rho=(R1-R2)/c;sig=math.sqrt(max(1-rho*rho,0.0))
    for sg in (1.0,-1.0):
        if not both and sg*(cx*hx+cy*hy+cz*hz)<0: continue
        lam=sg*math.sqrt(max(lam2,0.0));lam3=lam**3
        T00=math.acos(lam)+lam*math.sqrt(1-lam2);T1=2/3*(1-lam3)
        Mm=int(T/PI)
        if Mm>0 and T<T00+Mm*PI:   # check T_min(M)
            xo=0.0;Tm=T00+Mm*PI
            for it in range(12):
                u=1-xo*xo;y=math.sqrt(1-lam2*u)
                d1=(3*Tm*xo-2+2*lam3*xo/y)/u;d2=(3*Tm+5*xo*d1+2*(1-lam2)*lam3/y**3)/u;d3=(7*xo*d2+8*d1-6*(1-lam2)*lam**5*xo/y**5)/u
                xn=xo-d1*d2/(d2*d2-d1*d3/2) if d1!=0 else xo
                if abs(xo-xn)<1e-13: break
                xo=xn;Tm=_tof(xo,lam,Mm)
            if Tm>T: Mm-=1
        Mm=min(Mm,maxM)
        for M in range(0,Mm+1):
            for br in (0,1):
                if M==0:
                    if br==1: continue
                    if T>=T00: x0=-(T-T00)/(T-T00+4)
                    elif T<=T1: x0=T1*(T1-T)/(0.4*(1-lam**5)*T)+1
                    else: x0=(T/T00)**(0.69314718055994529/math.log(T1/T00))-1
                    x=_hh(T,x0,lam,0)
                elif br==0:
                    q=((M*PI+PI)/(8*T))**(2/3);x=_hh(T,(q-1)/(q+1),lam,M)
                else:
                    q=((8*T)/(M*PI))**(2/3);x=_hh(T,(q-1)/(q+1),lam,M)
                if not (abs(_tof(x,lam,M)-T)<=1e-9*T): continue   # unconverged root: not a real trajectory
                y=math.sqrt(1-lam2*(1-x*x))
                a1=lam*y-x;a2=rho*(lam*y+x)
                vr1=g*(a1-a2)/R1;vr2=-g*(a1+a2)/R2;vt=g*sig*(y+lam*x);vt1=vt/R1;vt2=vt/R2
                k=sg/cn;ux=cx*k;uy=cy*k;uz=cz*k
                p1x=r1x/R1;p1y=r1y/R1;p1z=r1z/R1;p2x=r2x/R2;p2y=r2y/R2;p2z=r2z/R2
                dv=math.sqrt((vr1*p1x+vt1*(uy*p1z-uz*p1y)-v1x)**2+(vr1*p1y+vt1*(uz*p1x-ux*p1z)-v1y)**2+(vr1*p1z+vt1*(ux*p1y-uy*p1x)-v1z)**2)
                dv+=math.sqrt((vr2*p2x+vt2*(uy*p2z-uz*p2y)-v2x)**2+(vr2*p2y+vt2*(uz*p2x-ux*p2z)-v2y)**2+(vr2*p2z+vt2*(ux*p2y-uy*p2x)-v2z)**2)
                if dv<best: best=dv
    return best
@nb.njit(cache=True,error_model='numpy')
def dv_exact(C,i,j,t1,tof,maxM=20):
    return dv_full(eph(C,i,t1),eph(C,j,t1+tof),tof*DAY,maxM)
