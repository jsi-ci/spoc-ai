"""Large stage B: splice the 90-deg low cluster into the stage-A path.  args: seed minutes stA.npy index"""
import sys
from solve_large import *
seed=int(sys.argv[1]);mins=float(sys.argv[2]);rng=np.random.default_rng(seed);t0=time.time()
S=Sub([t for t in TABS if os.path.exists(f'work/large_{t}.npz')],lambda inc,low:inc<1e9);print('nodes',S.n,'%.0fs'%(time.time()-t0),flush=True)
base,ex=np.load(sys.argv[3])[int(sys.argv[4])];base=base.astype(np.int64);ex=ex.astype(np.int8)
T=np.empty(len(base));print('base',fwdx(S.f.tab,base,ex,T))
L90=np.where(S.low&(np.abs(S.inc-90)<3))[0];res=[]
ks=[k for k in range(len(base)-1) if 104.3<T[k]<128 and (S.f.xid[base[k],L90]>=0).any() and (S.f.xid[L90,base[k+1]]>=0).any()]
print('candidate splice points',len(ks))
for k in rng.permutation(ks)[:14]:
    V=S.view(np.concatenate(([base[k]],L90)));V.rings([0,T[k]+.5,0,0,T[k],0],[7,7.5,5,28,30,20]);pi,w=V.hk(0.3);p,v=V.rbeam(3000,pi,0.8,9.9,9,18,int(rng.integers(1<<30)),0.02,0.0,maxch=14,start_node=0,t_start=T[k])
    if v<0: continue
    q=np.concatenate((base[:k],np.concatenate(([base[k]],L90))[p],base[k+1:])).astype(np.int64);x=exflags(S,q);T2=np.empty(len(q));vv=fwdx(S.f.tab,q,x,T2);res.append((vv,k,q,x));print('splice at %.1f: L90 %.2f d, total %.2f'%(T[k],v-T[k],vv),flush=True)
res.sort(key=lambda r:r[0]);pool=[(r[0],r[2],r[3]) for r in res[:3]]
while time.time()-t0<mins*60:
    for i in range(len(pool)):
        b,p,ex=pool[i];b2,p,ex,it,acc=lns(S.f.tab,p,ex,rng,40,W=int(rng.choice([1500,4000])),K=8,mlo=15,mhi=int(rng.choice([35,55])),k0=int(np.searchsorted(T,95)),temp=float(rng.choice([0.02,0.08,0.2])))
        pool[i]=(b2,p,ex);print('%.0fs %d lns %.3f -> %.3f it %d acc %d'%(time.time()-t0,i,b,b2,it,acc),breakdown(S,p,ex)[1],flush=True)
    pool.sort(key=lambda a:a[0]);pool=pool[:max(1,len(pool)-1)];np.save(f'work/stB_{seed}.npy',np.array([[p,ex] for b,p,ex in pool]))
