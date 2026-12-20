import sys; sys.path.insert(0,'src'); from common import *
d=np.load('data/masks_seed1.npz'); m=d['m']; rng=np.random.default_rng(0); e=[]
for _ in range(300):
    mp=int(rng.integers(6)); px,py=[float(int(v)) for v in rng.uniform(100,2600,2)]; al=float(rng.uniform(-3,3)); a=np.zeros(121,np.float32); b=a.copy()
    PL.L.view(mp,PL.H[mp]-int(py),int(px),al,a); rv.L.rv_view(mp,px,py,al,b); e.append(np.abs(a-b).max())
print('planner view vs exact view: max err',max(e))
def vel(f,v):
    fn,mn=np.linalg.norm(f),np.linalg.norm(v); lum=(2*fn*mn+9e-4)/(fn**2+mn**2+9e-4); di=(2-np.linalg.norm(f/fn-v/mn))/2; return 1/(1+(2*(1-di*np.sqrt(lum)))**3)
# along planned paths: best-mode velocity, and time with sticky modes
PL.L.prepare(8,3); s,t,paths=PL.plan(m); print('plan st8',s)
tot=[]
for sc in range(30):
    V,W=PL.samples([paths[sc]] if sc<5 else [np.zeros((2,2),int)]*0+[paths[sc]],4.) if sc<5 else (None,None)
    if V is None: continue
    vs=np.array([[vel(f,v) for f in m.reshape(4,121)] for v in V]); best=vs.max(1); print(sc,'plan %.3f'%(t[sc]/PL.TM[sc]),'resampled best-mode %.3f'%(1/np.mean(1/best)**-1), 'switches per 88px', np.mean(np.diff(vs.argmax(1))!=0)*22,'hist',np.bincount(vs.argmax(1),minlength=4))
x=init_net(m); rv.arch(ARCH); rv.features(x); fields(m); r=rv.ev(x,beta=1.,traj=True)
for sc in range(3):
    n=abs(r.T[sc])+1; T=r.tr[sc,:n]; print(sc,r.T[sc],'mean v',T[:,4].mean(),'mode hist',np.bincount(T[:,3].astype(int)),'frac v<.3',np.mean(T[:,4]<.3), 'turn std',np.std(np.diff(T[:,2])))
    print(np.round(T[:40,4],2)); print(T[:40,3].astype(int)); print(np.round(T[:40,2],2))
