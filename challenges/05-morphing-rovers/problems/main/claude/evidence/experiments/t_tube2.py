import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
x0=np.load('data/best_s4.npz')['x']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); P=np.load('data/s4_pts.npz'); r=rv.ev(x0,traj=True)
pts=[np.r_[P['p%d'%s],r.tr[s,:r.T[s]+1,:2]] for s in range(30)]
for h,R,nd in ((2.,24.,48),(1.5,20.,64)):
    t=time.time(); v,res=tube.build(x0,pts,R=R,h=h,nd=nd); print('tube h=%g V -> %.4f res %.2f %.0fs'%(h,np.mean((v-1)/rv.TM),res.max(),time.time()-t),flush=True)
    for nm,k in (('look1',dict(look=1)),('beam D2 nb1',dict(look=2,nb=1)),('beam D3 nb1',dict(look=3,nb=1)),('beam D3 nb3',dict(look=3,nb=3)),('beam D5 nb3',dict(look=5,nb=3))):
        t=time.time(); e=rv.ev(x0,beta=1.,xp=1,msup=1,nq2=9,**k); tt=time.time()-t; n=[rv.ev(x0,seed=q,beta=1.,xp=1,msup=1,nq2=9,noise=.05,**k).f for q in (0,1)]; print('  %-12s expert %.4f noise.05 %.4f  %.2fs'%(nm,e.f,np.mean(n),tt),flush=True)
