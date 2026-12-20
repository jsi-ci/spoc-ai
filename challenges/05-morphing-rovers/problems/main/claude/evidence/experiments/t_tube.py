import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
x0=np.load('data/best_s2_0.006.npz')['x']; x0[:484]=np.load('data/masks4_masks3_ref.npz')['m']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.))
T,tr=tube.beam(x0); print('beam200 (planner V) %.4f'%np.mean(T/rv.TM)); pts=[tr[s,:T[s]+1,:2].copy() for s in range(30)]
for h,R,nd in ((3.,30.,48),(2.,30.,48)):
    t=time.time(); v,res=tube.build(x0,pts,R=R,h=h,nd=nd); print('tube h=%g V_start-1 -> %.4f residual max %.3f nodes %d %.1fs'%(h,np.mean((v-1)/rv.TM),res.max(),rv.L.tube_nodes(0),time.time()-t))
    for lk in (1,2,3):
        r=rv.ev(x0,beta=1.,xp=1,msup=1,look=lk); n=[rv.ev(x0,seed=q,beta=1.,xp=1,msup=1,look=lk,noise=.06).f for q in (0,1)]; print('  look',lk,'expert %.4f reached %d noise.06 %.4f %.4f'%(r.f,(r.T>0).sum(),*n))
    T2,_=tube.beam(x0); print('  beam200 (tube V) %.4f'%np.mean(T2/rv.TM),flush=True)
