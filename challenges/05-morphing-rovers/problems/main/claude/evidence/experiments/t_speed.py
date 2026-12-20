import sys; sys.path.insert(0,'src'); from dagger import *; import time
d=np.load('data/best_d1.npz'); x=d['x']; rv.arch(ARCH); rv.features(x); planner(x[:484])
r=rv.ev(x); print('student',r.f)
for nm,k in (('student+labels',dict(xp=1)),('expert heading, student morph',dict(xp=3)),('student heading, expert morph',dict(xp=5)),('both expert',dict(xp=7))):
    t=time.time(); r=rv.ev(x,msup=1,qw=1.,look=2,**k); print(nm,'%.4f'%r.f,'%.3fs'%(time.time()-t)); 
t=time.time(); r=rv.ev(x,xp=1,msup=1,qw=1.,grad=2,modew=1.,store=1); print('fresh grad %.3fs'%(time.time()-t), rv.L.rv_bufn()); t=time.time(); 
for i in range(5): l,g2=rv.replay(x,np.arange(30),qw=1.,modew=1.)
print('replay30 %.4fs'%((time.time()-t)/5),'grad agree',np.abs(g2-r.g)[TR].max()/np.abs(r.g).max())
t=time.time(); l,g3=rv.replay(x,np.arange(30),qw=1.,modew=1.,conv=1,trainconv=1); print('replay30 conv %.3fs'%(time.time()-t),'dense vs direct conv grad diff',np.abs(g3-g2)[TR].max()/np.abs(g2).max())
t=time.time(); q=rv.ev(x,conv=1); print('direct conv eval %.4f (dense %.4f) %.2fs'%(q.f,rv.ev(x).f,time.time()-t))
