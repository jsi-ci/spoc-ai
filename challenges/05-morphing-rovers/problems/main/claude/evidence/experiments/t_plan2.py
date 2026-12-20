import sys; sys.path.insert(0,'src'); from plan2 import *
setup(8,3,4); t=time.time()
for f,K in (('data/k1_0.npz',1),('data/masks_seed1.npz',4),('data/k3_1.npz',3),('data/k2_1.npz',2)):
    m=np.load(f)['m']; t=time.time(); edges(m,K); t1=time.time(); 
    if f=='data/k1_0.npz': print('corridor nodes',L.p2_corridor(1.25,15.),'%.1fs'%(time.time()-t1)); t1=time.time(); edges(m,K); print('edges corridor %.1fs'%(time.time()-t1))
    t1=time.time(); v0=solve(0); t2=time.time(); v=solve(1); t3=time.time(); P=paths(1); V,W,M=samples(P); g=np.zeros(484,np.float32); l=PL.L.mask_grad_fixed(V,W,M,len(W),m.astype(np.float32),g)
    print(f,'K',K,'no-lock %.4f lock %.4f (resampled %.4f)'%(np.mean(v0/rv.TM),np.mean(v/rv.TM),l),'modes',np.bincount(M,minlength=4),'t edges %.1f solve0 %.1f solve1 %.1f'%(t1-t,t2-t1,t3-t2),flush=True)
