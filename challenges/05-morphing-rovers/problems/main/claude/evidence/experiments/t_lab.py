import sys; sys.path.insert(0,'src'); from dagger2 import *
x0=np.load('data/best_s2_0.006.npz')['x']; m1=np.load('data/masks4_masks3_ref.npz')['m']; rv.arch(ARCH); rv.features(x0); weights()
for nm,m in (('old masks',x0[:484].copy()),('new masks',m1)):
    x=x0.copy(); x[:484]=m; planner(m,c=(1.15,10.))
    for e in (dict(look=2),dict(look=3,nb=1,nq2=7)):
        rv.L.rv_buf(2000,1); r=rv.ev(x,grad=2,xp=1,msup=1,qw=1.,modew=1.,store=1,**e); l,g=rv.replay(x,np.arange(30),qw=1.,modew=1.); print(nm,e,'score %.4f regret/step %.4f'%(r.f,r.il/np.abs(r.T).sum()),'|g| %.3g'%np.linalg.norm(g),'buf',rv.L.rv_bufn())
        for opt,lr in (('soap',1e-3),):
            y=x.copy(); O=Soap(); ls=[]
            for i in range(200):
                l,g=rv.replay(y,np.arange(30),qw=1.,modew=1.,imw=.05); g[~TR]=0; g[I['MASK']]=0; O.step(y,g,lr*min(1,(i+1)/30)); ls.append(l/np.abs(r.T).sum())
            print('   fixed-data fit',np.round(ls[::25]+ls[-1:],4),'clean after %.4f'%rv.ev(y).f,flush=True)
