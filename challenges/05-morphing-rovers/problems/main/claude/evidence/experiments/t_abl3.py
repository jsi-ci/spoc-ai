import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
x0=np.load('data/best_s2_0.006.npz')['x']; x0[:484]=np.load('data/masks4_masks3_ref.npz')['m']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights(); lg=evlog.Log('ablation3')
T,tr=tube.beam(x0); pts=[tr[s,:T[s]+1,:2].copy() for s in range(30)]; v,res=tube.build(x0,pts,R=40.,h=3.); print('tube',np.mean((v-1)/rv.TM),flush=True)
base=dict(every=40.,fresh=10,cap=3000,guard=9.,noises=[0,0,.03,.06,.1],prefill=20,lr=2e-3,nrep=6,bs=10)
for nm,k in (('tube look1 q',dict(look=1)),('tube look1 q+mse',dict(look=1,imw=.5)),('tube look2 q',dict(look=2))):
    rv.L.rv_buf(3000,1); kk=dict(base); kk.update(k); print('==',nm); b,md,_=train2(x0.copy(),lg,120,tag='_'+nm.replace(' ','_'),**kk); print('   best %.4f med %.4f'%(b[0],md),flush=True)
