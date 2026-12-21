"""Large stage C: extend through the second chain and the 180-deg clusters.  args: seed minutes stB.npy fraction"""
import sys
from solve_large import *
seed=int(sys.argv[1]);mins=float(sys.argv[2]);rng=np.random.default_rng(seed);t0=time.time()
S=Sub('large_all',lambda inc,low:inc<1e9);S.rings([0,112,240,7.5,104,208],[7,7.5,7.5,28,34,28]);cand,nc=S.cands();log=Log(f'logs/large_evaluations_{seed}.csv');R=Runner(S,log)
base,ex=np.load(sys.argv[3])[0];base=base.astype(np.int64);ex=ex.astype(np.int8);T=np.empty(len(base));print('nodes',S.n,'base',fwdx(S.f.tab,base,ex,T),flush=True)
kL=max(k for k in range(len(base)) if S.low[base[k]]);pool=[];nd=0;L180=np.where(S.low&(S.inc>170))[0]
while time.time()-t0<mins*60*float(sys.argv[4]):
    k=int(rng.integers(kL,kL+15))
    head=base[:k];h=set(base[:k+1].tolist());rest=np.array([i for i in range(S.n) if i not in h and not (S.low[i] and S.inc[i]>170)]);V=S.view(np.concatenate(([base[k]],rest)))
    V.rings([0,0,240,0,T[k]-3,208],[7,7.5,7.5,28,25,28]);V.exempt(float(rng.uniform(1.8,3.2)),int(rng.integers(1,3)));pi,w=V.hk(float(rng.uniform(0.15,0.5)))
    t=time.time();p,v=V.rbeam(int(rng.choice([3000,8000])),pi,float(rng.uniform(0.4,1.1)),float(rng.uniform(9,9.8)),9,18,int(rng.integers(1<<30)),float(rng.choice([0.02,0.1,0.3])),0.3,maxch=14,start_node=0,t_start=T[k])
    if v<0:
        if V.n+v>15: nd+=1;continue
        p,ms=complete(V,p)
    q=np.concatenate((head,np.concatenate(([base[k]],rest))[p])).astype(np.int64);x=exflags(S,q);T2=np.empty(len(q));v=fwdx(S.f.tab,q,x,T2);tb=time.time()-t
    b,q,cur,acc,nex,nev=anneal_big(S.f.tab,q.copy(),-1,-1,cand,nc,0.3,0.003,4000000,int(rng.integers(1<<30)),10,kL,len(q)-1,400,0.03);R.st[0]+=nev
    # last low cluster: own phase sweep from the actual arrival time (cut possible a few nodes early for a better entry)
    V2=S.view(np.concatenate(([q[-1]],L180)));V2.rings([0,0,b+.5,0,0,b],[7,7.5,7.5,28,25,28]);pi,w=V2.hk(0.3);bb=None
    for cw in (9,12,7):
        p2,v2=V2.rbeam(3000,pi,0.8,9.9,cw,18,int(rng.integers(1<<30)),0.02,0.0,maxch=14,start_node=0,t_start=b)
        if v2>0 and (bb is None or v2<bb[0]): bb=(v2,p2)
        elif v2<0 and V2.n+v2<8 and bb is None: bb=(1e6,complete(V2,p2)[0])
    if bb is None: nd+=1;print('L180 failed at',v2,'from t',b);continue
    q=np.concatenate((q[:-1],np.concatenate(([q[-1]],L180))[bb[1]])).astype(np.int64);x=exflags(S,q);T2=np.empty(len(q));b0=b;b=fwdx(S.f.tab,q,x,T2)
    pool.append((b,q,x));print('%.0fs beam %.2f (%.0fs) sa %.3f full %.3f'%(time.time()-t0,v,tb,b0,b),breakdown(S,q,x)[1],flush=True)
print('dead ends',nd);pool.sort(key=lambda a:a[0]);pool=pool[:3]
while time.time()-t0<mins*60:
    for i in range(len(pool)):
        b,p,ex=pool[i];b2,p,ex,it,acc=lns(S.f.tab,p,ex,rng,45,W=int(rng.choice([1500,4000])),K=8,mlo=15,mhi=int(rng.choice([35,55])),k0=kL-60,temp=float(rng.choice([0.02,0.08,0.2])),stats=R.st)
        r,new=R.save(b2,p,ex,'stage_beam+anneal+window_LNS')
        pool[i]=(b2,p,ex);print('%.0fs %d lns %.3f -> %.3f official %s it %d acc %d'%(time.time()-t0,i,b,b2,r and (round(r['score'],4),r['physical']),it,acc),'NEW' if new else '',breakdown(S,p,ex)[1],flush=True)
    pool.sort(key=lambda a:a[0]);pool=pool[:max(1,len(pool)-1)];np.save(f'work/stC_{seed}.npy',np.array([[p,ex] for b,p,ex in pool]))
