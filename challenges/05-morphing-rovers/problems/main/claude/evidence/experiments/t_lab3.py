import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
x0=np.load('data/best_pol1.npz')['x']; rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights()
Tb,tr=tube.beam(x0); S=[rv.ev(x0,traj=True)]+[rv.ev(x0,traj=True,noise=.06,seed=q) for q in range(3)]
pts=[np.concatenate([tr[s,:Tb[s]+1,:2]]+[e.tr[s,:abs(e.T[s])+1,:2] for e in S]) for s in range(30)]; tube.build(x0,pts,R=30.,h=2.)
def buf():
    o=[]
    for i in range(rv.L.rv_bufn()): s=C.c_int(0); z=np.zeros((500,31),np.float32); n=rv.L.rv_bufget(i,C.byref(s),z.ctypes.data_as(C.c_void_p),500); o.append((s.value,z[:n].copy()))
    return o
for nm,k in (('look1',dict(look=1)),('D2',dict(look=2,nb=1,nq2=9)),('D3',dict(look=3,nb=1,nq2=9))):
    for nz in (0.05,.15):
        rv.L.rv_buf(3000,1); r=rv.ev(x0,seed=3,noise=nz,grad=2,xp=1,msup=1,qw=1.,modew=1.,store=1,**k); Z=np.concatenate([a for _,a in buf()]); q=Z[:,14:]; print(nm,nz,'score %.3f reach %d regret %.4f'%(r.f,(r.T>0).sum(),r.il/np.abs(r.T).sum()),'im std %.3f sat %.3f'%(Z[:,9].std(),(abs(Z[:,9])>.99).mean()),'max q mean %.2f'%q.max(1).mean(),'frac q>=19.9 %.4f'%(q>19.9).mean(),'morph w mean %.2f'%Z[Z[:,11]>0,11].mean())
    rv.L.rv_buf(3000,1); rg=np.random.default_rng(0)
    for z in range(20): rv.ev(x0,seed=90+z,grad=2,noise=float(rg.choice([0,.03,.06,.1])),xp=1,msup=1,qw=1.,imw=.5,modew=1.,store=1,**k)
    nb=rv.L.rv_bufn(); tri=np.arange(30,nb); te=np.arange(30); y=x0.copy(); O=Soap(); out=[]
    for i in range(400):
        if i%50==0: out.append((rv.replay(y,te,qw=1.,modew=1.,imw=.5)[0]/30/180,rv.ev(y).f))
        l,g=rv.replay(y,rg.choice(tri,10),qw=1.,modew=1.,imw=.5); g[~TR]=0; g[I['MASK']]=0; O.step(y,g,1e-3*min(1,(i+1)/100))
    print('   replay-only training: (holdout regret, clean score):',' '.join('%.3f/%.3f'%a for a in out),flush=True)
