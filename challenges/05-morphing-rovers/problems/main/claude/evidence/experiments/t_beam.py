import sys; sys.path.insert(0,'src'); from dagger2 import *; import time
x=np.load('data/milestone_1.3158.npz')['x']; rv.arch(ARCH); planner(x[:484]); rv.L.rv_beam.argtypes=[rv.fp,C.c_int,C.c_int,C.c_float,rv.ip,rv.fp]
for N,nq,cell in ((200,17,3.),(1000,17,3.),(4000,17,2.)):
    t=time.time(); T=np.zeros(30,np.int32); tr=np.zeros((30,500,6),np.float32); rv.L.rv_beam(x,N,nq,cell,T,tr); print(N,nq,cell,'beam exact score %.4f'%np.mean(T/rv.TM),(T>0).all(),'%.1fs'%(time.time()-t)); print(np.round(T/rv.TM,2),flush=True)
np.savez('data/beam_tr.npz',T=T,tr=tr)
