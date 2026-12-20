import sys; sys.path.insert(0,'src'); from train import *
m=np.load('data/k1_0.npz')['m'].reshape(4,121).copy(); m[1:]=m[0]; m=m.ravel(); rv.arch(ARCH); x=init_net(m); x[I['BO']]=[-2,0]; x[19046:19086]=0; rv.features(x); V=fields(m); lg=evlog.Log('k1a')
print('V',np.mean(V/rv.TM)); r=rv.ev(x,beta=1.); print('oracle K=1 exact: %.4f reached %d'%(r.f,(r.T>0).sum())); print(np.round(r.fit,2)); print(np.round(V/rv.TM,2))
x[0:0]=0; TR[19046:19086]=False; TR[628]=False
imitate(x,lg,2000); save('data/k1a_im.npz',x,0)
b=bptt(x.copy(),lg,10**6,tmax=180,lr=1e-4,tag='_lr1e-4')
b=bptt(x.copy(),lg,10**6,tmax=180,lr=3e-4,tag='_lr3e-4',best=b)
