"""(1+1) evolution strategy on the exact clean score: block-wise Gaussian mutations with self-adapting step sizes."""
import sys; sys.path.insert(0,'src'); from common import *; import evlog, time
from rv import TM
src,run,T,seed=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4])
rv.arch(ARCH); x=np.load(src)['x'].astype(np.float32).copy(); rv.features(x); lg=evlog.Log(run); rg=np.random.default_rng(seed)
def sub(a,b): return np.arange(a,b)
B={'mask':np.arange(484),'out':np.r_[sub(*idx['WO']),sub(*idx['BO'])],'wl4':np.r_[sub(*idx['WL4']),sub(*idx['BL4'])],'wr':sub(*idx['WR']),'wl3':np.r_[sub(*idx['WL3']),sub(*idx['BL3'])],'wi':np.r_[sub(*idx['WI']),sub(*idx['BIN'])],'wl2':sub(*idx['WL2'])}
names=list(B); sg={n:3e-3 for n in names}; sg['mask']=3e-3; st={n:[0,0] for n in names}; W=np.ones(len(names))
# arrival tie-break: use continuous arrival distance so that equal step counts still give a direction
def score(r): return r.f
r=rv.ev(x); best=r.f; f0=best; n0=time.time(); i=0; last=n0; acc=0; print('start %.6f'%best,flush=True); lg.add(x,best,int((r.T>0).sum()),'polish','clean','start')
def save(): np.savez('data/best_%s.npz'%run,x=x,f=best,arch=ARCH)
while time.time()-n0<T:
    n=names[rg.choice(len(names),p=W/W.sum())]; id=B[n]
    if rg.random()<.5: id=rg.choice(id,max(1,int(len(id)*rg.choice([.02,.1,.3]))),replace=False)
    s=sg[n]*np.exp(rg.normal()*.7); y=x.copy(); sc=np.sqrt((x[id]**2).mean())+1e-3; y[id]+=(rg.normal(size=len(id))*s*sc).astype(np.float32)
    if n=='mask':
        for k in range(4): y[k*121+60]=max(y[k*121+60],1e-3)
    np.clip(y,-100,100,out=y); r=rv.ev(y); i+=1; st[n][0]+=1; ok=r.f<=best; imp=r.f<best-1e-9
    lg.add(y,r.f,int((r.T>0).sum()),'polish','clean','mutate %s n=%d rel_sigma=%.2g parent_best=%.6f'%(n,len(id),s,best),'best_%s.npz'%run if imp else '')
    if ok: x=y; 
    if imp: best=r.f; acc+=1; st[n][1]+=1; save()
    sg[n]=float(np.clip(sg[n]*(1.15 if ok else .97),1e-5,.1))
    if time.time()-last>120: last=time.time(); print('%.0fs evals %d best %.6f accepted %d sig %s'%(last-n0,i,best,acc,{k:('%.1e'%sg[k],st[k][1]) for k in names}),flush=True); lg.flush()
save(); lg.flush(); r=rv.ev(x); print('final %.6f from %.6f evals %d'%(best,f0,i),np.round(r.fit,3),flush=True)
