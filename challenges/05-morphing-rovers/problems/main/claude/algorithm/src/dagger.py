"""DAgger: roll out the student (mixed with the look-ahead expert), supervise heading + morph commands with exact-dynamics lookahead."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from train import *; import plan2 as P2
def planner(m,K=4,margin=1.12,slack=15.,verbose=True,c=(1.2,12.)):
    P2.setup(8,3,4); P2.edges(m,K); P2.L.p2_corridor(*c); P2.edges(m,K); v=P2.solve(1,margin,slack); s=np.mean(v/rv.TM)
    if verbose: print('planner %.4f'%s,flush=True)
    return s
def replan(m,K=4,margin=1.12,slack=15.): P2.edges(m,K); v=P2.solve(1,margin,slack); return np.mean(v/rv.TM)
def dagger(x,lg,it=10**9,tmax=300,lr=2e-3,imw=1.,qw=0.,modew=1.,b0=1.,bfrac=.4,noise=.05,seed=0,best=None,tag='',every=100,look=2,ad=None,end=.03,wd=0.,nbeta=2,ev_every=5,conv=0,trainconv=0,gmax=300.):
    ad=ad or Adam(rv.NP); n0=time.time(); best=best or [99,x.copy()]; hist=[]; mask=np.ones(rv.NP,bool) if trainconv else TR.copy(); mask[I['MASK']]=False
    for i in range(it):
        el=time.time()-n0; fr=max(i/it,el/tmax)
        if fr>=1: break
        beta=max(0.,b0*(1-fr/bfrac)) if bfrac>0 else 0.; nz=noise if i%2 else 0.
        r=rv.ev(x,seed=seed+i,grad=2,imw=imw,qw=qw,xp=1,msup=1,look=look,modew=modew,beta=beta,noise=nz,conv=conv,trainconv=trainconv); g=r.g; g[~mask]=0; nr=int((r.T>0).sum()); clean=beta==0 and nz==0
        isb=clean and r.f<best[0]; lg.add(x,r.f,nr,'dagger'+tag,'clean' if clean else 'train-rollout beta=%.2f noise=%.2f'%(beta,nz),'it%d'%i,'best_%s.npz'%lg.run if isb else '')
        if isb: best[0]=r.f; best[1]=x.copy()
        hist.append((r.f,r.il/np.abs(r.T).sum()))
        n=np.linalg.norm(g); g*=min(1,gmax/max(n,1e-9)); s=min(1,(i+1)/50)*(end+(1-end)*.5*(1+np.cos(np.pi*fr)))
        ad.step(x,g,lr*s); 
        if wd: x[TR]*=1-lr*s*wd
        clampx(x)
        if beta>0 and i%20==19:
            q=rv.ev(x,conv=conv); isb=q.f<best[0]; lg.add(x,q.f,int((q.T>0).sum()),'dagger'+tag,'clean','it%d'%i,'best_%s.npz'%lg.run if isb else '')
            if isb: best[0]=q.f; best[1]=x.copy()
        if (i+1)%every==0:
            q=rv.ev(x,conv=conv); h=np.array(hist[-every:]); print('dg%s %d beta %.2f loss/step %.4f roll %.4f clean %.4f reached %d best %.4f |g| %.2g %.0fs'%(tag,i+1,beta,h[:,1].mean(),np.median(h[:,0]),q.f,(q.T>0).sum(),best[0],n,time.time()-n0),flush=True); save(evlog.R+'/data/best_%s.npz'%lg.run,best[1],best[0]); lg.flush()
    save(evlog.R+'/data/best_%s.npz'%lg.run,best[1],best[0],dict(last=x)); lg.flush(); return best,ad
if __name__=='__main__':
    m=np.load(sys.argv[1])['m']; run=sys.argv[2]; T=float(sys.argv[3]); rv.arch(ARCH); x=init_net(m); lg=evlog.Log(run); rv.features(x); planner(m)
    b,ad=dagger(x,lg,tmax=T*.6,imw=1.,qw=0,modew=1.,tag='_mse'); x=x if rv.ev(x).f<b[0]+.1 else b[1].copy()
    b,ad=dagger(x,lg,tmax=T*.4,lr=1e-3,imw=.05,qw=1.,modew=1.,bfrac=0,tag='_q',best=b); r=rv.ev(b[1]); print(r.f); print(np.round(r.fit,2))
