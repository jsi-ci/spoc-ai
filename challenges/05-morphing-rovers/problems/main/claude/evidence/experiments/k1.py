import sys; sys.path.insert(0,'src'); from masks import *; import evlog
lg=evlog.Log('k_study'); L.prepare(12,3); V0,W0=samples(straight(),8.); i0=np.mgrid[0:11,0:11]; fw=(5-i0[0]).ravel(); rt=(i0[1]-5).ravel()
rng=np.random.default_rng(0)
for K in (1,2,3):
    for r in range(3 if K>1 else 1):
        m=np.where(np.arange(484).reshape(4,121)%2,1e3,-1e3).astype(np.float32); m[0]=1
        for k in range(1,K): th=np.pi*(k-1)+rng.normal()*.5; g=rng.uniform(.5,1.2); m[k]=1+g*(np.cos(th)*fw+np.sin(th)*rt)
        m=m.ravel(); m,_,_=descend(m,V0,W0,150,K=K); tr=[]
        for o in range(7):
            s,t,p=plan(m); tr.append(s); lg.add(m,s,30,'mode_count_study_fixed2','surrogate(path planner)','K=%d restart %d outer %d %s'%(K,r,o,desc(m))); V,W=samples(p,8.); m,l,c=descend(m,V,W,200,K=K)
        print(K,r,np.round(tr,3),desc(m),c,flush=True); np.savez('data/k%d_%d.npz'%(K,r),m=m,s=tr[-1])
lg.flush()
