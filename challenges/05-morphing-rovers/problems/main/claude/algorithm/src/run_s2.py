import sys; sys.path.insert(0,'src'); from dagger2 import *
x0=np.load('data/best_d1.npz')['x']; rv.arch(ARCH); rv.features(x0); planner(x0[:484]); weights()
for lr in (6e-3,):
    lg=evlog.Log('s2_%g'%lr); rv.L.rv_buf(2000,1); b,md,_=train2(x0.copy(),lg,float(sys.argv[1]) if len(sys.argv)>1 else 420,lr=lr,tag='_soap_%g'%lr,every=60.,nrep=6,fresh=10); r=rv.ev(b[1]); print(lr,'best %.4f final median %.4f'%(b[0],md),np.round(r.fit,2),flush=True)
