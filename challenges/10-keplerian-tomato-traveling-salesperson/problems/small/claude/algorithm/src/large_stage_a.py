"""Large stage A: low cluster 0 deg, high cluster 0 deg, first chain, high cluster 90 deg.  args: seed minutes"""
import sys
from solve_large import *
seed=int(sys.argv[1]);mins=float(sys.argv[2]);rng=np.random.default_rng(seed)
S=Sub(('L0','H0','H0c','c1b','x0','H90','H90c'),lambda inc,low:(low&(inc<45))|(~low&(inc<92.4)));S.rings([0,0,0,8,104,0],[7,5,5,28,30,20]);cand,nc=S.cands();pool=[];t0=time.time()
while time.time()-t0<mins*60*0.4 or len(pool)<2:
    ex_=S.exempt(float(rng.uniform(1.8,3.0)),int(rng.integers(1,3)));pi,w=S.hk(float(rng.uniform(0.15,0.5)))
    p,v=S.rbeam(int(rng.choice([3000,10000])),pi,float(rng.uniform(0.4,1.1)),float(rng.uniform(9,9.8)),9,18,int(rng.integers(1<<30)),float(rng.choice([0.02,0.1,0.3])),0.5,maxch=14)
    if v<0:
        if S.n+v>15: continue
        p,ms=complete(S,p);v=S.profile(p)[-1]
    b,p,cur,acc,nex,nev=anneal_big(S.f.tab,p.copy(),-1,-1,cand,nc,0.3,0.003,6000000,int(rng.integers(1<<30)),10,1,S.n-1,400,0.03);pool.append((b,p));print('%.0fs beam %.2f sa %.3f'%(time.time()-t0,v,b),flush=True)
pool.sort(key=lambda a:a[0]);pool=[(b,p,exflags(S,p)) for b,p in pool[:4]]
while time.time()-t0<mins*60:
    for i in range(len(pool)):
        b,p,ex=pool[i];b2,p,ex,it,acc=lns(S.f.tab,p,ex,rng,30,W=int(rng.choice([1500,4000])),K=8,mlo=15,mhi=int(rng.choice([35,55])),temp=float(rng.choice([0.02,0.08,0.2])))
        pool[i]=(b2,p,ex);print('%.0fs %d lns %.4f -> %.4f it %d acc %d'%(time.time()-t0,i,b,b2,it,acc),breakdown(S,p,ex)[1],flush=True)
    pool.sort(key=lambda a:a[0]);pool=pool[:max(1,len(pool)-1)];np.save(f'work/stA_{seed}.npy',np.array([[S.nodes[p],ex] for b,p,ex in pool]))
