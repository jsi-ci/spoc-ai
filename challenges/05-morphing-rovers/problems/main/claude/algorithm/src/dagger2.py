import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from dagger import *; from soap import Soap
def weights(cap=3.): w=np.minimum(130./rv.TM,cap).astype(np.float32); rv.L.rv_weights(w); return w
def train2(x,lg,tmax,lr=1e-3,opt='soap',imw=.05,qw=1.,modew=1.,fresh=10,nrep=5,bs=10,cap=1500,noise=.05,seed=0,best=None,tag='',every=30.,look=2,nb=0,nq2=7,end=.05,recent=1.0,O=None,it=10**9,quiet=False,bfrac=0.,mask=None,warm=30,guard=.12,skw={},prefill=0,noises=None,ema=0.):
    i0=0; xe=x.astype(np.float64).copy(); te=[]; O=O or (Soap(**skw) if opt=='soap' else Adam(rv.NP)); rg=np.random.default_rng(seed); n0=time.time(); best=best or [99,x.copy()]; nx=every; hist=[]; tr=[]; rv.L.rv_buf(cap,0); perm=[]; m=TR.copy() if mask is None else mask.copy(); m[I['MASK']]=False; i=0
    k=dict(imw=imw,qw=qw,modew=modew)
    def upd(g,s):
        g=g.copy(); g[~m]=0
        if opt=='soap': O.step(x,g,lr*s)
        else: O.step(x,g,lr*s)
        clampx(x)
    for z in range(prefill):
        nz=float(rg.choice([0,.03,.06,.1,.15])); r=rv.ev(x,seed=seed+90000+z,grad=2,xp=1,msup=1,look=look,nb=nb,nq2=nq2,noise=nz,beta=float(rg.choice([0,0,.3])),store=1,**k); lg.add(x,r.f,int((r.T>0).sum()),'dagger2'+tag,'buffer prefill noise=%.2f'%nz,'prefill%d'%z)
    n0=time.time()
    while i<it:
        el=time.time()-n0; fr=max(i/it,el/tmax); 
        if fr>=1: break
        s=min(1,(i-i0+1)/warm)*(end+(1-end)*.5*(1+np.cos(np.pi*fr))); beta=max(0.,1-fr/bfrac) if bfrac>0 else 0.
        if len(perm)<fresh: perm=list(rg.permutation(30))
        ids=np.array([perm.pop() for _ in range(fresh)]); rv.subset(ids); nz=(float(rg.choice(noises)) if noises else (noise if i%2 else 0.)); r=rv.ev(x,seed=seed+i,grad=2,xp=1,msup=1,look=look,nb=nb,nq2=nq2,noise=nz,beta=beta,store=1,**k); rv.subset()
        hist.append(r.il/np.abs(r.T[ids]).sum()); upd(r.g,s); lg.add(x,r.f,int((r.T[ids]>0).sum()),'dagger2'+tag,'train-rollout subset %s noise=%.2f beta=%.2f'%('-'.join(map(str,ids)),nz,beta),'it%d'%i)
        nb=rv.L.rv_bufn()
        for _ in range(nrep if nb>=3*bs else 0): l,g=rv.replay(x,rg.integers(0,nb,bs),**k); upd(g,s)
        if i%6==0:
            q=rv.ev(x); isb=q.f<best[0]; lg.add(x,q.f,int((q.T>0).sum()),'dagger2'+tag,'clean','it%d'%i,'best_%s.npz'%lg.run if isb else ''); tr.append(q.f)
            if isb: best[0]=q.f; best[1]=x.copy()
            if len(tr)>8 and np.median(tr[-5:])>best[0]+guard: x[:]=best[1]; O=Soap(**skw) if opt=='soap' else Adam(rv.NP); lr*=.5; i0=i; tr.clear(); print('  guard: reset to best %.4f, lr -> %.2g'%(best[0],lr),flush=True)
        if ema:
            xe+=(1-min(ema,(i+1)/(i+10)))*(x-xe)
            if i%12==0:
                y=xe.astype(np.float32); q=rv.ev(y); isb=q.f<best[0]; lg.add(y,q.f,int((q.T>0).sum()),'dagger2'+tag,'clean (weight average)','it%d'%i,'best_%s.npz'%lg.run if isb else ''); te.append(q.f)
                if isb: best[0]=q.f; best[1]=y.copy()
        i+=1
        if time.time()-n0>nx: 
            nx+=every; print('%s %5.0fs it %d regret/step %.4f clean med %.4f avg-weights med %.4f last %.4f reached %d best %.4f'%(tag,time.time()-n0,i,np.mean(hist[-60:]),np.median(tr[-15:]),np.median(te[-8:]) if te else 0,tr[-1],(q.T>0).sum(),best[0]),flush=True); save(evlog.R+'/data/best_%s.npz'%lg.run,best[1],best[0],dict(last=x)); lg.flush()
    save(evlog.R+'/data/best_%s.npz'%lg.run,best[1],best[0],dict(last=x,avg=xe.astype(np.float32))); lg.flush(); return best,np.median(tr[-15:]),O
if __name__=='__main__':
    x0=np.load('data/best_d1.npz')['x']; rv.arch(ARCH); rv.features(x0); planner(x0[:484]); weights(); lg=evlog.Log('optcmp')
    for opt,lr in (('adam',1e-3),('soap',1e-3),('soap',3e-3)):
        rv.L.rv_buf(1500,1); b,md,_=train2(x0.copy(),lg,110,lr=lr,opt=opt,tag='_%s_%g'%(opt,lr),every=36.); print(opt,lr,'best %.4f final median %.4f'%(b[0],md),flush=True)
