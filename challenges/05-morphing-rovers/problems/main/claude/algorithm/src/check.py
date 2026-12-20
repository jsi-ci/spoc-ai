import sys,time,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'official'); sys.path.insert(0,'src')
import numpy as np, torch, rv
import morphing_udp_official as m
u=m.morphing_rover_UDP(); 
# view check
rng=np.random.default_rng(0); e=0
for _ in range(200):
    mp=rng.integers(6); px,py=rng.uniform(100,2600,2).astype(np.float32); al=float(rng.uniform(-7,7)); 
    a=u.env.extract_local_view(torch.tensor([px,py]),al,mp)[1].numpy(); b=np.zeros(121,np.float32); rv.L.rv_view(int(mp),px,py,al,b); e=max(e,np.abs(a.ravel()-b).max())
print('max view err',e)
x=u.example(); s,d=u.pretty(x,verbose=False); rv.arch(x[-7:].astype(int)); t=time.time(); r=rv.ev(x[:rv.NP],conv=1,traj=True); t=time.time()-t
off=np.array([[d[i][j]['fitness'][0] for j in range(5)] for i in range(6)]).ravel()
print('official',s[0],'fast',r.f,'time %.2f'%t); print(np.round(off,4)); print(np.round(r.fit,4)); print('max diff',np.abs(off-r.fit).max())
