import sys,time,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *; import evlog
TR=np.ones(rv.NP,bool); TR[I['WC1']]=TR[I['WC2']]=TR[I['BC1']]=TR[I['BC2']]=False   # conv frozen
LRS=np.ones(rv.NP,np.float32); LRS[I['MASK']]=10.
def save(path,x,f,extra=None): np.savez(path,x=x,f=f,arch=ARCH,**(extra or {}))
def clampx(x):
    np.clip(x,-100,100,out=x)
    for k in range(4): x[k*121+60]=max(x[k*121+60],1e-3)
def imitate(x,lg,it,lr=2e-3,b0=1.0,seed=0,noise=0.03,every=100,t0=None):
    ad=Adam(rv.NP); n0=time.time()
    for i in range(it):
        beta=max(0.,b0*(1-i/(0.6*it))); r=rv.ev(x,seed=seed+i,grad=2,imw=1.,beta=beta,noise=noise); g=r.g; g[~TR]=0; g[I['MASK']]=0
        n=np.linalg.norm(g); g*=min(1,300/n) if n>0 else 1
        lg.add(x,r.f,int((r.T>0).sum()),'imitation','expert-mix beta=%.2f noise=%.2f'%(beta,noise),'it%d'%i)
        ad.step(x,g,lr*min(1,(it-i)/(0.3*it))*min(1,(i+1)/50)); clampx(x)
        if (i+1)%every==0:
            q=rv.ev(x); lg.add(x,q.f,int((q.T>0).sum()),'imitation','clean','it%d'%i); print('im %d beta %.2f loss/step %.4f mix %.3f clean %.4f reached %d  %.0fs'%(i+1,beta,r.il/np.abs(r.T).sum(),r.f,q.f,(q.T>0).sum(),time.time()-n0),flush=True)
    return x
def bptt(x,lg,it,lr=3e-4,seed=0,noise=0.0,lam=3.,fgrad=1,disc=1.0,best=None,tag='',every=200,tmax=1e9,modew=0.,clip=1.0,maskmul=1.,ad=None,sched=True,b2=.999):
    ad=ad or Adam(rv.NP,b2=b2); n0=time.time(); best=best or [99,x.copy()]; fs=[]
    for i in range(it):
        el=time.time()-n0
        if el>tmax: break
        r=rv.ev(x,seed=seed+i,grad=1,fgrad=fgrad,lam=lam,noise=noise if (i%2 or noise==0) else 0.,disc=disc,modew=modew); g=r.g; g[~TR]=0; nr=int((r.T>0).sum())
        clean=noise==0 or i%2==0; isb=clean and r.f<best[0]; lg.add(x,r.f,nr,'bptt'+tag,'clean' if clean else 'noisy %.3f'%noise,'it%d'%i,'best_%s.npz'%lg.run if isb else '')
        if isb: best[0]=r.f; best[1]=x.copy()
        if clean: fs.append(r.f)
        n=np.linalg.norm(g); 
        if n>clip: g*=clip/n
        fr=max(i/it,el/tmax); s=(1-fr)*.95+.05 if sched else 1.
        L=LRS.copy(); L[I['MASK']]*=maskmul; ad.step(x,g,lr*s*L*min(1,(i+1)/30)); clampx(x)
        if (i+1)%every==0: print('bp%s %d cur %.4f med %.4f best %.4f reached %d |g| %.3g  %.0fs'%(tag,i+1,r.f,np.median(fs[-every:]),best[0],nr,n,time.time()-n0),flush=True); save(evlog.R+'/data/best_%s.npz'%lg.run,best[1],best[0]); lg.flush()
    save(evlog.R+'/data/best_%s.npz'%lg.run,best[1],best[0]); lg.flush(); return best
if __name__=='__main__':
    m=np.load('data/masks_seed1.npz')['m']; rv.arch(ARCH); x=init_net(m); rv.features(x); fields(m); lg=evlog.Log('t1')
    imitate(x,lg,1500); save('data/t1_im.npz',x,0)
    bptt(x,lg,10**6,tmax=400,lr=3e-4)
