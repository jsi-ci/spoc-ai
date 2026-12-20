import sys,time; sys.path.insert(0,'src'); from common import *
d=np.load(sys.argv[1]); m=d['m']; print('surrogate',d['s']); x=init_net(m); rv.arch(ARCH); t=time.time(); rv.features(x); print('features %.1fs'%(time.time()-t))
t=time.time(); V=fields(m); print('fields %.1fs'%(time.time()-t),'V score st8',np.mean(V/rv.TM))
for look in (30,):
    r=rv.ev(x,beta=1.0); print('oracle heading + greedy morphing, exact dynamics: %.4f'%r.f, 'reached',(r.T>0).sum()); print(np.round(r.fit,3)); print(np.round(V/rv.TM,3))
perm=[]
import itertools
for p in range(4):
    q=[p]+[k for k in range(4) if k!=p]; y=x.copy(); y[I['MASK']]=m.reshape(4,121)[q].ravel(); r=rv.ev(y,beta=1.0); print(q,r.f)
t=time.time(); r=rv.ev(x,grad=1,fgrad=1,lam=5); print('student random: %.3f, grad time %.3f'%(r.f,time.time()-t))
