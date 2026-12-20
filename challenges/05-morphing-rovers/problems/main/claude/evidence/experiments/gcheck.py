import sys; sys.path.insert(0,'src'); from train import *
d=np.load(sys.argv[1] if len(sys.argv)>1 else 'data/best_k1a.npz'); x=d['x']; rv.arch(ARCH); rv.features(x)
def cont(x,**k):
    r=rv.ev(x,traj=True,**k); o=np.zeros(30)
    for s in range(30):
        n=abs(r.T[s])+(1 if r.T[s]>0 else 0); p=r.tr[s,n-1,:2]; q=r.tr[s,n-2,:2]; dd=np.hypot(*(p-SC[s,2:])); dp=np.hypot(*(q-SC[s,2:])); o[s]=(r.T[s]-(6-dd)/max(dp-dd,.5))/TM[s] if r.T[s]>0 else np.nan
    return o
from rv import SC,TM
f0=cont(x); print(np.nanmean(f0))
for fg,lam in ((1,0.),(0,0.),(1,3.),(1,30.)):
    g=rv.ev(x,grad=1,fgrad=fg,lam=lam).g.astype(float); g[~TR]=0; print('fgrad',fg,'lam',lam,'|g|',np.linalg.norm(g))
    for nm,sl in (('mask',slice(0,121)),('WL4',I['WL4']),('WO',slice(19086,19126)),('BO1',slice(629,630)),('WL2',I['WL2'])):
        e=np.zeros_like(g); e[sl]=g[sl]; n=np.linalg.norm(e); u=e/n; out=[]
        for eps in (1e-4,1e-3,3e-3,1e-2):
            sc=eps*(np.abs(x[sl]).mean()+1e-2)*np.sqrt(np.size(x[sl])); a=cont((x+sc*u).astype(np.float32)); b=cont((x-sc*u).astype(np.float32)); dd=(a-b)/(2*sc); ok=~np.isnan(dd); out.append((np.median(dd[ok]),dd[ok].sum()/30,ok.sum()))
        print('  %-5s pred %.4g  fd(sum/30):'%(nm,n),' '.join('%.3g(%d)'%(b,c) for a,b,c in out))
