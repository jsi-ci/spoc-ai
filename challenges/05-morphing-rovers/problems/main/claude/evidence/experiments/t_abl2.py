import sys; sys.path.insert(0,'src'); from dagger2 import *; import time
x0=np.load('data/best_s2_0.006.npz')['x']; x0[:484]=np.load('data/masks4_masks3_ref.npz')['m']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights(); lg=evlog.Log('ablation2')
for h,D,nb,nq in ((0,1,0,0),(0,3,1,7),(1,2,1,1),(1,3,1,7),(1,4,1,7),(2,4,1,7),(1,4,2,7)):
    rv.L.rv_hold(h); t=time.time(); k=dict(look=D if nb else 2,nb=nb,nq2=nq); print('hold',h,'D',D,'nb',nb,'expert %.4f noise.06 %.4f %.4f'%(rv.ev(x0,beta=1.,xp=1,msup=1,**k).f,rv.ev(x0,beta=1.,xp=1,msup=1,noise=.06,**k).f,rv.ev(x0,seed=5,beta=1.,xp=1,msup=1,noise=.06,**k).f),'%.2fs'%((time.time()-t)/3),flush=True)
base=dict(every=30.,fresh=10,cap=3000,guard=9.,noises=[0,0,.03,.06,.1],prefill=15,lr=2e-3,nrep=6,bs=10)
for nm,h,k in (('beam mse',0,dict(look=3,nb=1,imw=1.,qw=0.)),('hold1 beam q',1,dict(look=3,nb=1)),('hold1 beam q+mse',1,dict(look=3,nb=1,imw=.5,qw=1.)),('hold1 D4 q',1,dict(look=4,nb=1))):
    rv.L.rv_hold(h); rv.L.rv_buf(3000,1); kk=dict(base); kk.update(k); print('==',nm); b,md,_=train2(x0.copy(),lg,60,tag='_'+nm.replace(' ','_'),**kk); print('   best %.4f med %.4f'%(b[0],md),flush=True)
