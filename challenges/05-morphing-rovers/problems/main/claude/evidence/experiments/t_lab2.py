import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
x0=np.load('data/best_pol1.npz')['x']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights()
Tb,tr=tube.beam(x0); pts=[np.r_[tr[s,:Tb[s]+1,:2],e] for s,e in enumerate([q for q in [rv.ev(x0,traj=True)] for q in [q.tr[s,:abs(q.T[s])+1,:2] for s in range(30)]])]; tube.build(x0,pts,R=30.,h=2.)
D={}
for nm,k in (('look1',dict(look=1)),('D2',dict(look=2,nb=1,nq2=9)),('D3',dict(look=3,nb=1,nq2=9)),('D3nb3',dict(look=3,nb=3,nq2=9))):
    rv.L.rv_buf(3000,1); r=rv.ev(x0,grad=2,xp=1,msup=1,qw=1.,modew=1.,store=1,**k); A={}
    for i in range(rv.L.rv_bufn()): s=C.c_int(0); o=np.zeros((500,31),np.float32); n=rv.L.rv_bufget(i,C.byref(s),o.ctypes.data_as(C.c_void_p),500); A[s.value]=o[:n].copy()
    D[nm]=A; Z=np.concatenate([A[s] for s in range(30)]); q=Z[:,14:]; print(nm,'f %.4f regret/step %.4f'%(r.f,r.il/np.abs(r.T).sum()),'im: mean %.3f std %.3f sat %.3f'%(Z[:,9].mean(),Z[:,9].std(),(abs(Z[:,9])>.99).mean()),'Q at ends-min: %.2f %.2f, mid(8) %.3f'%(q[:,0].mean(),q[:,-1].mean(),q[:,8].mean()),'morph labels: n %d pos %.2f wmean %.2f'%((Z[:,11]>0).sum(),(Z[Z[:,11]>0,10]>0).mean(),Z[Z[:,11]>0,11].mean()))
a=np.concatenate([D['look1'][s] for s in range(30)])
for nm in ('D2','D3','D3nb3'):
    b=np.concatenate([D[nm][s] for s in range(30)]); d=b[:,9]-a[:,9]; print(nm,'vs look1: corr im %.3f rms diff %.3f'%(np.corrcoef(a[:,9],b[:,9])[0,1],np.sqrt((d**2).mean())),'same states',np.abs(a[:,:9]-b[:,:9]).max()); m=(a[:,11]>0)&(b[:,11]>0); print('   morph label agreement %.3f'%(a[m,10]==b[m,10]).mean())
    rq=np.corrcoef(a[:,14:].ravel(),b[:,14:].ravel())[0,1]; print('   Q corr %.3f'%rq)
i=40; print('example Q look1',np.round(D['look1'][1][i,14:],2)); print('example Q D2   ',np.round(D['D2'][1][i,14:],2)); print('example Q D3   ',np.round(D['D3'][1][i,14:],2))
