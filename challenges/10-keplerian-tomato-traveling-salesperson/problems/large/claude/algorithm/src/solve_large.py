"""Large: phase-sweep beam (Held-Karp potentials) -> annealing -> window-beam LNS -> exact polish.
python solve_large.py seed minutes [warm]"""
import csv
from large_stage import *
from lns import *
TABS=('L0','H0','H0c','c1b','x0','H90','H90c','H90d','H90x','x90','L90','c2b','H180','H180c','L180','x180','xc1','xc2')
def exflags(S,p,sp=(-1,-1)):
    ex=np.zeros(len(p),np.int8)
    for k in range(1,len(p)):
        if S.f.rid[p[k-1],p[k]]<0 or (p[k-1]==sp[0] and p[k]==sp[1]): ex[k]=1
    return ex
@nb.njit(cache=True)
def _insbest(tab,p,x):
    n=len(p);T=np.empty(n+1);bv=1e18;bk=0;q=np.empty(n+1,np.int64)
    for k in range(1,n+1):
        q[:k]=p[:k];q[k]=x;q[k+1:]=p[k:]
        if tab[5][q[k-1],x]<0 or (k<n and tab[5][x,q[k+1]]<0): continue
        v=forward(tab,q,-1,-1,T)
        if v<bv: bv=v;bk=k
    return bk,bv
def complete(S,p):
    h=set(p.tolist());miss=[i for i in range(S.n) if i not in h]
    for x in miss:
        k,v=_insbest(S.f.tab,p,x);k=k if v<1e17 else len(p);p=np.concatenate((p[:k],[x],p[k:])).astype(np.int64)
    return p,miss
def spare_of(S,p,ex):
    """the leg that carries the non-mandatory exception, as a node pair"""
    for k in range(1,len(p)):
        if ex[k] and S.low[p[k-1]]==S.low[p[k]]: return int(p[k-1]),int(p[k])
    return -1,-1
class Runner:
    def __init__(s,S,log=None): s.S=S;s.log=log;s.u=official('large');s.st=[0]
    def est(s):
        g=np.full(1051,-1);g[s.S.nodes]=np.arange(s.S.n);f=s.S.f
        return lambda i,j,t,x:(lk(f.tab,(f.xid if x else f.rid)[g[i],g[j]],t) if (f.xid if x else f.rid)[g[i],g[j]]>=0 else 1e9)
    def save(s,v,p,ex,tag):
        q=s.S.nodes[p];x=polish(s.S.C,s.S.P,q,ex,s.est());r=check('large',x,s.S.C,s.S.P,s.u) if x is not None else None
        s.log.add(tag,r,v,s.st[0],q,ex);new=bool(r and r['physical'] and save_solution('large',x,r));return r,new
def breakdown(S,p,ex):
    T=np.empty(len(p));v=fwdx(S.f.tab,p,ex,T);out=[];g0=None
    for k in range(len(p)):
        c=S.inc[p[k]];g=('L%d'%(90*round(c/90))) if S.low[p[k]] else ('H%d'%(90*round(c/90)) if abs(c-90*round(c/90))<2.4 else 'c%d'%(1+(c>90)))
        if g!=g0 and (not out or k-out[-1][1]>12 or g[0]=='L' or (g0 and g0[0]=='L')): out.append((g,k,T[k]))
        g0=g
    return v,' '.join('%s@%.1f'%(g,t) for g,k,t in out),T
def respare(S,p,ex,NX=5):
    """try to move the spare exception to its exactly best leg"""
    base=exflags(S,p);T=np.empty(len(p));v0=fwdx(S.f.tab,p,ex,T)
    if ex.sum()>NX: v0=1e9;ex=base
    if base.sum()>=NX: return base
    i,j=best_spare(S.f.tab,p,NX);best=(v0,ex)
    for sp in ((i,j),(-1,-1)):
        x=exflags(S,p,sp);v=fwdx(S.f.tab,p,x,T)
        if v<best[0]-1e-9: best=(v,x)
    return best[1]
def low_sweep(S,a,ids,t,rng,tries=4):
    """best sweep through a complete low cluster entered from node a at time t; returns (time,order)"""
    V=S.view(np.concatenate(([a],ids)));g=int(np.round(S.inc[ids[0]]/90));te=[0.]*6;te[g]=t+.5;V.rings(te,[7.3]*6);pi,w=V.hk(float(rng.uniform(.2,.4)));bb=(1e9,None);loc=np.concatenate(([a],ids))
    V.grp[0]=-1
    for q in range(tries):
        p,v=V.rbeam(3000,pi,float(rng.uniform(.5,1.1)),9.9,float(rng.uniform(6,14)),18,int(rng.integers(1<<30)),0.02,0.0,maxch=14,start_node=0,t_start=t)
        if v>0 and v<bb[0]: bb=(v,loc[p][1:])
    return bb
def rebuild(S,p,ex,rng,cand,nc,back,st):
    """re-sweep everything from a random cut up to the next low cluster, then re-enter that cluster"""
    sp=spare_of(S,p,ex);n=len(p);T=np.empty(n);v0=fwdx(S.f.tab,p,ex,T);g=2 if back else 1
    isL=S.low[p]&(np.round(S.inc[p]/90)==g);e=int(np.where(isL)[0].min());e2=int(np.where(isL)[0].max())+1;prev=int(np.where(S.low[p]&(np.round(S.inc[p]/90)==g-1))[0].max())+1
    c=float(S.inc[p[prev:e]].max());u=rng.random()
    k=int(rng.integers(prev+3,e-20)) if u<0.6 else int(np.searchsorted(T,T[e]-rng.uniform(28,45)));k=max(k,prev+3)
    ids=p[k:e];V=S.view(ids);hc=np.round(S.inc[ids]/90)==g;hk_=hc&(np.abs(S.inc[ids]-90*g)<2.4);tH=T[k:e][hk_];te=[T[k]]*6;D=[25.]*6;te[3+g]=float(np.quantile(tH,.04))+rng.uniform(-2,2);D[3+g]=float(rng.uniform(22,34))
    if not back: D[4]*=.6
    V.rings(te,D);V.grp[V.grp==3+g-1]=-1;V.exempt(float(rng.uniform(1.6,3)),int(rng.integers(1,3)));pi,w=V.hk(float(rng.uniform(.15,.6)))
    q,v=V.rbeam(int(rng.choice([2000,8000,20000])),pi,float(rng.uniform(.3,1.3)),float(rng.uniform(8.5,9.9)),9,float(rng.uniform(10,24)),int(rng.integers(1<<30)),float(rng.choice([.01,.1,.3])),0.,maxch=14,start_node=0,t_start=T[k])
    if v<0:
        if V.n+v>12: return None
        q,_=complete(V,q)
    h=np.concatenate((p[:k],ids[q])).astype(np.int64)
    b,h,cur,acc,nex,nev=anneal_big(S.f.tab,h,sp[0],sp[1],cand,nc,float(rng.choice([.1,.2,.4])),0.003,2500000,int(rng.integers(1<<30)),10,k-10,len(h)-1,300,0.03);st[0]+=nev
    if b>T[e-1]+2.5: return None
    t2,o=low_sweep(S,h[-1],p[e:e2],b,rng)
    if o is None: return None
    q=np.concatenate((h,o,p[e2:])).astype(np.int64);x=exflags(S,q,sp);x=respare(S,q,x);T2=np.empty(n);return fwdx(S.f.tab,q,x,T2)+50*max(int(x.sum())-5,0),q,x,b
if __name__=='__main__':
    # python solve_large.py seed minutes start.npy
    seed,mins=int(sys.argv[1]),float(sys.argv[2]);rng=np.random.default_rng(seed);t0=time.time()
    S=Sub('large_all',lambda inc,low:inc<1e9);cand,nc=S.cands();R=Runner(S,Log(os.path.join(ROOT,'logs',f'large_evaluations_lns{seed}.csv')));mine=os.path.join(ROOT,'work',f'large_best_{seed}.npy')
    T=np.empty(S.n);cur=[]
    for p,ex in np.load(sys.argv[3]): p,ex=p.astype(np.int64),ex.astype(np.int8);ex=respare(S,p,ex);cur.append((fwdx(S.f.tab,p,ex,T)+50*max(int(ex.sum())-5,0),p,ex))
    cur.sort(key=lambda c:c[0]);print('start',[round(c[0],3) for c in cur],flush=True);b,p,ex=cur[0];best=(b,p,ex)
    k=0
    def improve(p,ex,sec,label):
        global best
        ch=np.where((~S.low[p])&(np.abs(S.inc[p]-90*np.round(S.inc[p]/90))>2.4))[0]
        pick=(lambda rng,m:int(ch[rng.integers(len(ch))])-int(rng.integers(0,m))) if rng.random()<0.5 else None
        tp=float(rng.choice([0.0,0.03,0.1,0.25]));b1,p1,x1,it,acc=lns(S.f.tab,p,ex,rng,sec,W=int(rng.choice([1000,2500,5000])),K=8,mlo=12,mhi=int(rng.choice([30,50])),temp=tp,pick=pick,stats=R.st,big=float(rng.choice([0.0,0.03,0.1])),Wbig=int(rng.choice([8000,20000])))
        x1=respare(S,p1,x1);b1=fwdx(S.f.tab,p1,x1,T)+50*max(int(x1.sum())-5,0);r=None
        if b1<best[0]-1e-6 or k<=1: r,new=R.save(b1,p1,x1,f'{label}+window_beam_LNS(temp={tp})');best=(b1,p1.copy(),x1.copy());np.save(mine,np.array([[p1,x1]]))
        print('%.0fs %s -> %.4f best %.4f official %s it %d acc %d ex %s'%(time.time()-t0,label,b1,best[0],r and (round(r['score'],5),r['physical']),it,acc,[round(float(T[i]),1) for i in np.where(x1)[0]]),breakdown(S,p1,x1)[1] if r else '',flush=True)
        return b1,p1,x1
    while time.time()-t0<mins*60:
        k+=1;u=rng.random()
        if k>1 and u<0.55 or (k==1 and best[0]>258):
            back=rng.random()<0.6 or best[0]>258;C=[]
            t1=time.time()
            while time.time()-t1<35:
                c=rebuild(S,*(best[1:] if rng.random()<.7 else (p,ex)),rng,cand,nc,back,R.st)
                if c is not None: C.append(c)
            if not C: continue
            C.sort(key=lambda c:c[0]);print('  rebuild %s: %d candidates, best %.3f (cluster reached %.2f)'%('back' if back else 'front',len(C),C[0][0],C[0][3]),flush=True)
            if C[0][0]<best[0]+2.5: b1,p1,x1=improve(C[0][1],C[0][2],25,'resweep')
            else: continue
            if b1<b+0.3: b,p,ex=b1,p1,x1
        else: b,p,ex=improve(p,ex,40,'lns')
        if k%4==0:
            for g in glob.glob(os.path.join(ROOT,'work','large_best_*.npy')):
                try: q,y=np.load(g)[0]
                except Exception: continue
                q,y=q.astype(np.int64),y.astype(np.int8);v=fwdx(S.f.tab,q,y,T)
                if y.sum()<=5 and v<best[0]-1e-6: best=(v,q,y);b,p,ex=best;print('  adopt %.4f'%v,flush=True)
