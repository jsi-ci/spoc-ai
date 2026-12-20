import sys; sys.path.insert(0,'src'); from train import *
from rv import SC,TM
x=np.load('data/best_k1a.npz')['x']; rv.arch(ARCH); rv.features(x)
def dist(x,n):
    r=rv.ev(x,traj=True,pad=n); p=r.tr[:,n-1,:2]; return np.hypot(*(p-SC[:,2:]).T)/4/TM/30
for n in (1,2,3,5,10,20,40):
    for fg in (1,):
        g=rv.ev(x,grad=1,fgrad=fg,lam=0.,pad=n).g.astype(float); g[~TR]=0; print('n',n,'|g| %.3g'%np.linalg.norm(g))
        for nm,sl in (('mask',slice(0,121)),('WO',slice(19086,19126)),('WL2',I['WL2']),('WR',I['WR']),('WI',I['WI'])):
            e=np.zeros_like(g); e[sl]=g[sl]; nn=np.linalg.norm(e); 
            if nn==0: continue
            u=e/nn; out=[]
            for eps in (1e-3,1e-2,5e-2):
                sc=eps*(np.abs(x[sl]).mean()+1e-2)*np.sqrt(np.size(x[sl])); out.append((dist((x+sc*u).astype(np.float32),n)-dist((x-sc*u).astype(np.float32),n)).sum()/(2*sc))
            print('  %-5s pred %.4g  fd:'%(nm,nn),' '.join('%.4g'%b for b in out))
