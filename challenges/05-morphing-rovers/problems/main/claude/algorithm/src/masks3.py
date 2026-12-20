"""Multi-start mask search with structurally different mask families, scored by the cooldown-aware planner."""
import sys; sys.path.insert(0,'src'); from plan2 import *; import evlog
i0=np.mgrid[0:11,0:11]; fw=(5-i0[0]).ravel(); rt=(i0[1]-5).ravel(); mk=lambda *a: np.array([c+f*fw+r*rt for c,f,r in a],np.float32).ravel()
ST=dict(D=mk((1.41,0,0),(2,1.1,0),(2,-.65,-.9),(2,-.65,.9)),E=mk((1.41,0,0),(1.87,.8,.75),(1.97,-.63,.7),(2.41,0,-1.69)),F=mk((1.3,0,0),(2.2,0,-1.5),(2.2,0,1.5),(3.5,0,0)),G=mk((1.3,0,0),(2,1.1,0),(2,-1,0),(3.5,0,0)),
 I=mk((1.41,0,0),(2,-1.0,0),(2,.7,-.9),(2,.7,.9)),H=mk((1.4,0,0),(1.6,.5,0),(2.4,1.3,-.6),(2.2,-.9,.6)))
L.p2_startvals.argtypes=[fp]; setup(8,3,3); m0=np.load('data/masks2_A.npz')['m']; edges(m0); print('corridor',L.p2_corridor(1.08,6.),flush=True); wt=1/rv.TM/30; lg=evlog.Log('masks3'); its=int(sys.argv[1]); allb={}
for n in sys.argv[2].split(','):
    m=ST[n] if n in ST else np.load(n)['m'].astype(np.float32); best=9; tr=[]; t=time.time(); tag=n if n in ST else 'ref'
    for i in range(its):
        edges(m); v=solve(1); sv=np.zeros(120,np.float32); L.p2_startvals(sv); ks=(sv.reshape(30,4)*wt[:,None]).sum(0); s=np.mean(v/rv.TM); k0=int(np.argmin(ks)); tr.append(float(ks.min()))
        if ks[k0]<best: best=float(ks[k0]); mm=m.reshape(4,121).copy(); mm[[0,k0]]=mm[[k0,0]]; np.savez('data/masks3_%s.npz'%tag,m=mm.ravel(),s=best)
        lg.add(m,s,30,'mask_route_search3','surrogate(cooldown-aware planner, 8 px grid)','start %s it%d mean/fwd/right slope per mask: %s'%(n,i,PL.desc(m)),'masks3_%s.npz'%tag if ks[k0]==best else ''); lg.flush()
        if i<its-1: P=paths(1); V,W,M=samples(P,3); m,l0,l1=descend(m,V,W,M,150,0.03)
    print(n,'best %.4f'%best,np.round(tr,4),PL.desc(m),'%.0fs'%(time.time()-t),flush=True)
