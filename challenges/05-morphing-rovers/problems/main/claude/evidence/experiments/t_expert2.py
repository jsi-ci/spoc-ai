import sys; sys.path.insert(0,'src'); from dagger2 import *; import time
x=np.load('data/milestone_1.3158.npz')['x']; rv.arch(ARCH); rv.features(x); planner(x[:484])
print('look2 %.4f'%rv.ev(x,beta=1.,xp=1,msup=1,look=2).f)
for D,nb,nq in ((1,1,1),(3,1,7),(4,2,7),(6,2,7),(6,3,9),(10,3,7),(16,3,7)):
    t=time.time(); r=rv.ev(x,beta=1.,xp=1,msup=1,look=D,nb=nb,nq2=nq); print(D,nb,nq,'expert2 %.4f reached %d  %.2fs'%(r.f,(r.T>0).sum(),time.time()-t),flush=True)
r=rv.ev(x,beta=1.,xp=1,msup=1,look=6,nb=2,nq2=7,noise=.05); print('noise .05',r.f)
