import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
src,run,T,lr,D,nb,nq2=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]),int(sys.argv[7]); nmax=float(sys.argv[8]) if len(sys.argv)>8 else .08
x0=np.load(src)['x'].copy(); rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights(6.); lg=evlog.Log(run)
def cover(Tb,tr,x): 
    S=[rv.ev(x,traj=True)]+[rv.ev(x,traj=True,noise=.06,seed=q) for q in range(3)]
    return [np.concatenate([tr[s,:Tb[s]+1,:2]]+[e.tr[s,:abs(e.T[s])+1,:2] for e in S]) for s in range(30)]
Tb,tr=tube.beam(x0); v,_=tube.build(x0,cover(Tb,tr,x0),R=26.,h=3.); Tb,tr=tube.beam(x0); v,_=tube.build(x0,cover(Tb,tr,x0),R=36.,h=2.); kw=dict(look=D,nb=nb,nq2=nq2)
e=[rv.ev(x0,beta=1.,xp=1,msup=1,noise=n,seed=1,**kw).f for n in (0,.03,.06)]; print('tube V %.4f beam %.4f student %.4f expert %.4f noisy %.4f %.4f'%(np.mean((v-1)/rv.TM),np.mean(Tb/rv.TM),rv.ev(x0).f,*e),flush=True)
b,md,_=train2(x0.copy(),lg,T,lr=lr,tag='_'+run,every=180.,fresh=10,nrep=8,bs=10,imw=.5,qw=1.,cap=4000,end=.02,prefill=30,noises=[0,0,nmax/4,nmax/2,nmax],guard=.5,ema=.995,**kw); r=rv.ev(b[1]); print('best %.4f final median %.4f'%(b[0],md),np.round(r.fit,2),flush=True)
