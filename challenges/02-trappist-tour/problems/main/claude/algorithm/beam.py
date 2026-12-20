"""Beam search over sequence / revolutions / encounter epochs of the Trappist tour.

run2(ta, tb, lam, cfg) returns the best complete tours whose first encounter lies in the
arrival window [ta, tb] (days after T_START) for the scalarisation  T + lam*DV.
Every partial tour kept by the beam is re-optimised (lm_opt) at every depth."""
import sys, time, math
import numpy as np
from kernel import *
from search import *
from lm import *

# speed excess e <-> epoch of the periapsis passage of the incoming hyperbola
def etable():
    rows=[]
    q=0.009*AU
    for e in np.arange(-600,3400,50.):
        E=(V_START+e)**2/2-MU/R_START
        # exact hyperbolic time from R_START to periapsis q
        a=MU/(2*E); ec=1+q/a; H=np.arccosh((R_START/a+1)/ec)
        rows.append((e,(ec*np.sinh(H)-H)*np.sqrt(a**3/MU)/DAY))
    return np.array(rows)
ET=etable()

def mk(n): return (np.zeros((n,27)),np.zeros((n,7),np.int64),np.zeros(n),np.zeros(n),np.zeros((n,3)),np.zeros(n,np.int64),np.zeros(n))

def energies(O,n,depth):
    E=np.zeros(n)
    for i in range(n):
        p=eph(O[1][i,depth-1],O[2][i]); r=math.sqrt(p[0]**2+p[1]**2+p[2]**2); v=O[4][i]
        E[i]=(v@v/2-MU/r)/1e6
    return E


# longest leg considered per depth (days)
TM=[0,0,110.,70.,50.,40.,32.]

def describe(x,s):
    dv=np.zeros(7); f=fitness(x,s,0.,dv)
    return 'seq '+''.join('bcdefgh'[i] for i in s)+f' DV {f[0]:.1f} T {f[1]:.2f} t1 {x[2]:.1f} legs '+' '.join(f'{v:.1f}' for v in x[6::4])+' dv '+' '.join(f'{v:.0f}' for v in dv)+f' viol {f[2]:.2g}'

@njit(**NJ)
def polish_states(X, S, tt, DD, VV, JJ, KK, depth, lam, wE, itmax, eps):
    """LM on all partial tours; KK receives ranking key J + wE*E"""
    n = 0
    for b in range(len(tt)):
        x = X[b].copy()
        f, T, D, vi, ve = lm_opt(x, S[b], depth, lam, 1.0, wE, itmax, eps, 2e-3)
        if vi > 0 or not (f < 1e6):
            KK[b] = JJ[b] + wE * 0.0 + 1e3; continue
        X[b] = x; tt[b] = T; DD[b] = D; VV[b] = ve[0:3]; JJ[b] = T + lam * D; KK[b] = JJ[b] + wE * ve[3]
    return 0

def dedup(key, tt, V, M, last, B, capg, dt=0.02, dv=60.):
    o = np.argsort(key); keep = []; cnt = {}; seen = set()
    for i in o:
        g = (int(M[i]), int(last[i]))
        if cnt.get(g, 0) >= capg: continue
        d = (g, round(tt[i] / dt), round(V[i, 0] / dv), round(V[i, 1] / dv))
        if d in seen: continue
        seen.add(d); cnt[g] = cnt.get(g, 0) + 1; keep.append(i)
        if len(keep) >= B: break
    return np.array(keep, dtype=np.int64)

class Cfg2:
    Bp=[0,0,3000,3000,3000,2500,2000]      # states polished per depth
    B =[0,0,1500,1500,1500,1200,1200]      # states expanded per depth
    capp=[0,0,600,300,200,200,200]; capg=[0,0,400,200,120,120,120]
    wE=[0,0,.35,.22,.14,.08,.04]; thr=[0,700.,600.,500.,400.,350.,350.]; mper=[0,0,12,10,8,6,5]
    NS=24.; itmax=20; N1=25000; T1=180.; n1step=.1; NS1=28.; lmit=12; nfin=800; nret=200; p1=-1; p2=-1

def run2(ta, tb, lam, cfg=Cfg2, verbose=False, buf={}):
    if not buf:
        buf['c']=np.zeros((1500000,12)); buf['a']=mk(200000); buf['b']=mk(200000); buf['P']=np.zeros(200000,np.int64)
    t0=time.time(); w=cfg
    nc=first_scan(ta,tb,max(1,int(round((tb-ta)/w.n1step))),lam,w.T1,w.thr[1],w.NS1,ET,buf['c'],w.p1,w.p2)
    c=buf['c'][:nc]; c=c[np.argsort(c[:,0])][:w.N1]
    A=buf['a']; BB=buf['b']
    n=first_refine(c,lam,25,*A)
    for depth in range(2,7):
        st,key=reduce_states(A,n,depth,lam,w)
        if verbose: print(f'depth {depth} n={n} kept={len(key)} bestJ={st[6].min():.2f} key={key.min():.2f} t={time.time()-t0:.1f}s')
        n=expand_level(st[0],st[1],st[2],st[3],st[4],st[5],depth,lam,TM[depth],w.thr[depth],w.mper[depth],w.NS,w.itmax,1e9,*BB,buf['P'])
        A,BB=BB,A
        if n==0: return None
    return finish(A,n,lam,w,verbose,t0)

def reduce_states(A,n,depth,lam,w):
    E=energies(A,n,depth)
    i=dedup(A[6][:n]+w.wE[depth]*E,A[2],A[4],A[5],A[1][:,depth-1],w.Bp[depth],w.capp[depth])
    st=[a[i].copy() for a in A]; key=np.zeros(len(i))
    polish_states(st[0],st[1],st[2],st[3],st[4],st[6],key,depth,lam,w.wE[depth],w.lmit,1.0)
    i=dedup(key,st[2],st[4],st[5],st[1][:,depth-1],w.B[depth],w.capg[depth])
    return [a[i].copy() for a in st],key[i]

def finish(A,n,lam,w,verbose,t0):
    i=dedup(A[6][:n],A[2],A[4],A[5],A[1][:,6],w.nfin,10**9)
    st=[a[i].copy() for a in A]; key=np.zeros(len(i))
    if verbose: print(f'final n={n} best before polish {st[6].min():.2f} t={time.time()-t0:.1f}s')
    polish_states(st[0],st[1],st[2],st[3],st[4],st[6],key,7,lam,0.,80,.3)
    o=np.argsort(key)[:w.nret]
    if verbose: print(f'final best={key[o[0]]:.2f} t={time.time()-t0:.1f}s')
    return st[0][o],st[1][o],st[6][o],st[3][o],st[2][o]
if __name__=='__main__':
    ta,tb,lam=map(float,sys.argv[1:4])
    R=run2(ta,tb,lam,verbose=True)
    for i in range(8): print(f'{R[2][i]:.2f}',describe(R[0][i],R[1][i]))
