import sys; sys.path.insert(0,'src'); from dagger2 import *
src=sys.argv[4] if len(sys.argv)>4 else 'data/best_s2_0.006.npz'
x0=np.load(src)['x']; x0[:484]=np.load('data/masks4_masks3_ref.npz')['m']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights()
T=float(sys.argv[1]); lr=float(sys.argv[2]); run=sys.argv[3]; print('start clean %.4f'%rv.ev(x0).f,flush=True)
lg=evlog.Log(run); b,md,_=train2(x0.copy(),lg,T,lr=lr,tag='_'+run,every=120.,fresh=10,nrep=8,bs=15,look=3,nb=1,nq2=7,cap=3000,end=.02,prefill=30,noises=[0,0,.03,.06,.1]); r=rv.ev(b[1]); print('best %.4f final median %.4f'%(b[0],md),np.round(r.fit,2),flush=True)
