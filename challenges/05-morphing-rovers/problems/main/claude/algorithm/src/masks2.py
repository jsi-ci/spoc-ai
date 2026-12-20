"""Mask optimisation against the cooldown-aware planner: plan -> fix route+mode sequence -> descend masks -> replan."""
import sys; sys.path.insert(0,'src'); from plan2 import *; import evlog
src,tag,its,lr=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]); K=int(sys.argv[5]) if len(sys.argv)>5 else 4
L.p2_startvals.argtypes=[fp]; lg=evlog.Log('masks2_'+tag); m=np.load(src)['m'].astype(np.float32); setup(8,3,4); edges(m,K); print('corridor',L.p2_corridor(1.12,8.),flush=True); best=9; wt=1/rv.TM/30
for i in range(its):
    t=time.time(); edges(m,K); v=solve(1); sv=np.zeros(120,np.float32); L.p2_startvals(sv); ks=(sv.reshape(30,4)[:,:K]*wt[:,None]).sum(0); s=np.mean(v/rv.TM); k0=int(np.argmin(ks))
    if ks[k0]<best: best=float(ks[k0]); mm=m.reshape(4,121).copy(); mm[[0,k0]]=mm[[k0,0]]; np.savez('data/masks2_%s.npz'%tag,m=mm.ravel(),s=best)
    lg.add(m,s,30,'mask_route_search2','surrogate(cooldown-aware planner, 8 px grid)','it%d K=%d fwd/right slope per mask: %s'%(i,K,PL.desc(m)),'masks2_%s.npz'%tag if ks[k0]==best else ''); lg.flush()
    P=paths(1); V,W,M=samples(P,4); m,l0,l1=descend(m,V,W,M,120,lr); print(i,'plan %.4f (start-mode values %s) best %.4f | fixed-route loss %.4f -> %.4f'%(s,np.round(ks,3),best,l0,l1),PL.desc(m),np.bincount(M,minlength=4),'%.0fs'%(time.time()-t),flush=True)
