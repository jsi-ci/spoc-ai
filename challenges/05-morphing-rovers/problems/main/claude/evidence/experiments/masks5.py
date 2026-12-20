"""Robust mask refinement: descend masks along exact beam trajectories plus noisy closed-loop rollouts of expert and student."""
import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube; from masks4 import exsamples
from plan2 import descend
src,out,its,lr=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]); x=np.load(src)['x'].copy(); rv.arch(ARCH); rv.features(x); lg=evlog.Log('masks5'); best=9; P2.setup(8,3,4); P2.edges(x[:484]); P2.L.p2_corridor(1.12,8.)
for i in range(its):
    t=time.time(); P2.edges(x[:484]); P2.solve(1,1.08,10.); 
    T,tr=tube.beam(x) if i==0 else (T,tr); 
    def paths(T,tr,extra=()):
        o=[]
        for s in range(30): o.append(np.concatenate([tr[s,:T[s]+1,:2]]+[e.tr[s,:abs(e.T[s])+1,:2] for e in extra]))
        return o
    sr=[rv.ev(x,traj=True),rv.ev(x,traj=True,noise=.05,seed=1)]
    v,res=tube.build(x,paths(T,tr,sr),R=26.,h=2.); T,tr=tube.beam(x); b=np.mean(T/rv.TM)
    ex=[rv.ev(x,traj=True,seed=q,beta=1.,xp=1,msup=1,look=1,noise=.04) for q in range(4)]; e0=rv.ev(x,beta=1.,xp=1,msup=1,look=1).f; rob=np.mean([e.f for e in ex]); sc=.5*(b+rob)
    lg.add(x[:484],sc,30,'mask_robust_refine','exact dynamics, mean of beam-search (%.4f) and noisy expert (%.4f)'%(b,rob),'it%d %s'%(i,PL.desc(x[:484])),out if sc<best else '')
    if sc<best: best=sc; np.savez(out,m=x[:484].copy(),s=sc)
    print(i,'V %.4f beam %.4f expert %.4f noisy %.4f | mean %.4f best %.4f  student %.4f  %.0fs'%(np.mean((v-1)/rv.TM),b,e0,rob,sc,best,sr[0].f,time.time()-t),flush=True)
    V,W,M=exsamples(T,tr,x[:484]); Vs,Ws,Ms=[V],[W],[M]
    for e in ex:
        if not (e.T>0).all(): continue
        # recorded rows are states AFTER each step; shift mode by using recorded mode at that state
        V,W,M=exsamples(e.T-1,e.tr,x[:484]); Vs.append(V);Ws.append(W);Ms.append(M)
    n=len(Vs); m2,l0,l1=descend(x[:484],np.concatenate(Vs),np.concatenate(Ws)/n,np.concatenate(Ms),120,lr); print('   fixed-traj %.4f -> %.4f'%(l0,l1),flush=True); x[:484]=m2; lg.flush()
