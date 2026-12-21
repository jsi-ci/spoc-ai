import sys; from lp import *
K=float(sys.argv[1]); h,inn,sol=solve(K,1.0,200)
d=np.array(sol.row_dual); m=len(on); v=np.zeros(S); v[on]=d[:m]; v-=offcost
rc=-(red(v)+d[m]); np.save(f'rc_{int(K)}.npy',rc); np.save(f'dual_{int(K)}.npy',v)
fam=np.where(orb<188,0,np.where(orb<479,1,2)); g0=red(sg.astype(float))
for t in (0.01,1,2,3,5,7,10,12,15,20): print(t,[(int(((rc<=t)&(fam==k)).sum()), int(g0[(rc<=t)&(fam==k)].min()) if ((rc<=t)&(fam==k)).any() else None) for k in range(3)], (rc<=t).sum())
x=np.array(sol.col_value); print('frac',np.sort(x[m:])[::-1][:30]); print('dual hist',np.histogram(v[on],10,(0,1))); print('min rc',rc.min(), 'M',M)
