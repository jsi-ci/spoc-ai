import sys; sys.path.insert(0,'src'); from dagger2 import *
x0=np.load('data/best_s2_0.006.npz')['x']; x0[:484]=np.load('data/masks4_masks3_ref.npz')['m']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights(); lg=evlog.Log('ablation')
base=dict(every=25.,fresh=10,cap=3000,guard=9.,noises=[0,0,.03,.06,.1],prefill=15)
for nm,k in (('look2 lr2e-3',dict(look=2,lr=2e-3,nrep=6,bs=10)),('beam lr2e-3',dict(look=3,nb=1,lr=2e-3,nrep=6,bs=10)),('beam lr2e-3 modew.2',dict(look=3,nb=1,lr=2e-3,nrep=6,bs=10,modew=.2)),('beam lr5e-4',dict(look=3,nb=1,lr=5e-4,nrep=6,bs=10))):
    rv.L.rv_buf(3000,1); kk=dict(base); kk.update(k); print('==',nm); b,md,_=train2(x0.copy(),lg,75,tag='_'+nm.replace(' ','_'),**kk); print('   best %.4f med %.4f'%(b[0],md),flush=True)
