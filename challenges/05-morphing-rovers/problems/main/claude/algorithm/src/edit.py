"""Localised-edit hill climbing on the exact mission score.
A mutation changes one decision (steering or morph command) at one step of one scenario through a rank-1 weight update whose
input direction is whitened by the covariance of all visited activations, so other states are disturbed as little as possible."""
import sys; sys.path.insert(0,'src'); from common import *; import evlog, time
from concurrent.futures import ThreadPoolExecutor
from rv import TM
L=rv.L; ip=rv.ip; fp=rv.fp; dp=np.ctypeslib.ndpointer(np.float64,flags='C')
L.rv_one.restype=C.c_double; L.rv_one.argtypes=[fp,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_float)]; L.rv_check.argtypes=[fp,C.c_int,dp,C.c_double,dp,ip,fp,ip]; L.rv_act.argtypes=[fp,C.c_int,fp]
S={k:slice(*v) for k,v in idx.items()}
def one(x,s): T=C.c_int(0); f=C.c_float(0); r=L.rv_one(x,s,C.byref(T),C.byref(f)); return r,T.value,f.value
def acts(x,s): o=np.zeros((500,389),np.float32); n=L.rv_act(x,s,o); return o[:n].copy()
class Edit:
    def __init__(e,x,seed,kt=.3): e.x=x.copy(); e.rg=np.random.default_rng(seed); e.kt=kt; e.refresh()
    def refresh(e):
        x=e.x; r=[one(x,s) for s in range(30)]; e.fit=np.array([a for a,_,_ in r]); e.T=np.array([b for _,b,_ in r],np.int32); e.fr=np.array([c for *_,c in r],np.float32); e.cov()
    def cov(e):
        e.A=[acts(e.x,s) for s in range(30)]; Z=np.concatenate(e.A).astype(np.float64); one_=np.ones((len(Z),1)); H3p=np.concatenate([np.r_[np.zeros((1,40)),a[:-1,345:385]] for a in e.A]).astype(np.float64)
        f=lambda P:P.T@P/len(P); e.C2=f(np.c_[Z[:,9:265],Z[:,265:305],one_]); e.C3=f(np.c_[Z[:,305:345],H3p,one_]); e.Co=f(np.c_[Z[:,345:385],one_]); e.inv={}
    def Ci(e,w,l):
        if (w,l) not in e.inv: M=getattr(e,w); e.inv[(w,l)]=np.linalg.inv(M+l*np.trace(M)/len(M)*np.eye(len(M)))
        return e.inv[(w,l)]
    def obj(e,fit,fr): return fit+e.kt*np.where(fit<400/TM*1.2,fr,0)/TM
    def propose(e,s):
        rg=e.rg; a=e.A[s]; n=len(a); x=e.x; y=x.copy(); morph=rg.random()<.3; sw=np.where((a[:,387]==0)&(a[:,388]>0))[0]
        if morph and len(sw): t=int(rg.choice(sw)); al=-float(a[t,385])*(1+rg.exponential(.5)); w=x[S['WO']][:40].astype(float)
        else: morph=False; t=int(rg.integers(n)); al=float(rg.choice([-1,1])*10**rg.uniform(-2.3,0)); w=x[S['WO']][40:].astype(float)
        m=int(rg.choice([1,1,2,4,8])); t1=min(n,t+m); lam=float(rg.choice([1e-6,1e-5,1e-4,1e-3,1e-2])); kind=rg.random(); H3=a[t,345:385].astype(float); d3=(1-H3**2)*w
        if kind<.15: phi=np.r_[a[t:t1,345:385].mean(0),1.].astype(float); C_='Co'
        elif kind<.45: hp=a[max(t-1,0):max(t1-1,1),345:385].mean(0)*(t>0); phi=np.r_[a[t:t1,305:345].mean(0),hp,1.].astype(float); C_='C3'
        else: phi=np.r_[a[t:t1,9:305].mean(0),1.].astype(float); C_='C2'
        f=e.Ci(C_,lam)@phi; f/=max(phi@f,1e-12)
        if C_=='Co':
            o=0 if morph else 40; d=(al*f).astype(np.float32); y[S['WO'].start+o:S['WO'].start+o+40]+=d[:40]; y[S['BO'].start+(0 if morph else 1)]+=d[40]; rep='out'
        elif C_=='C3':
            J=d3; u=al*J/max(J@J,1e-9)+ (rg.normal(size=40)*rg.choice([0,0,.1])*abs(al)); D=np.outer(u,f).astype(np.float32); y[S['WL4']]+=D[:,:40].ravel(); y[S['WR']]+=D[:,40:80].ravel(); y[S['BL4']]+=D[:,80]; rep='h3'
        else:
            H2=a[t,305:345].astype(float); J=(1-H2**2)*(x[S['WL4']].reshape(40,40).T.astype(float)@d3); u=al*J/max(J@J,1e-9)+(rg.normal(size=40)*rg.choice([0,0,.1])*abs(al)); D=np.outer(u,f).astype(np.float32); y[S['WL2']]+=D[:,:256].ravel(); y[S['WL3']]+=D[:,256:296].ravel(); y[S['BL3']]+=D[:,296]; rep='h2'
        np.clip(y,-100,100,out=y); return y,'%s s%d t%d m%d %s d=%.3g lam=%.0e'%(rep,s,t,m,'morph' if morph else 'steer',al,lam)
def climb(x,run,T,seed,kt=.3,Tref=None,verbose=120):
    lg=evlog.Log(run); e=Edit(x,seed,kt); rg=e.rg; best=e.fit.mean(); bx=x.copy(); n0=time.time(); last=n0; np_=0; nc=0; na=0; nb=0; st={}; print('start %.6f'%best,flush=True); lg.add(x,best,int((e.T>0).sum()),'local_edit','clean','start'); ex=ThreadPoolExecutor(2); since=0
    def work(s): y,rep=e.propose(s); return s,y,rep,one(y,s)
    while time.time()-n0<T:
        gap=np.clip(e.T-(Tref if Tref is not None else e.T*.97),.5,None)/TM; p=gap/gap.sum()*.6+.4/30; ss=rg.choice(30,16,p=p)
        for s,y,rep,(f,t,fr) in list(ex.map(work,ss)):
            np_+=1; s=int(s); base=e.obj(e.fit,e.fr); g=base[s]-(f+kt*fr/TM[s] if t>0 else f)
            lg.add(y,f,int(t>0),'local_edit','single-scenario %d screen'%s,rep+' parent_best=%.6f'%best)
            if t<=0 or g<=1e-7: continue
            nc+=1; fit=e.fit.copy(); TT=e.T.copy(); ff=e.fr.copy(); od=np.r_[np.argsort(-e.sens),].astype(np.int32)
            ok=L.rv_check(y,s,e.fit,g,fit,TT,ff,od); fit[s]=f; TT[s]=t; ff[s]=fr
            if not ok: continue
            new=e.obj(fit,ff).sum(); e.sens=.98*e.sens+.02*(abs(fit-e.fit)>1e-9); tot=fit.mean(); lg.add(y,tot,int((TT>0).sum()),'local_edit','clean',rep,'best_%s.npz'%run if tot<best-1e-9 else '')
            if (TT>0).all() and new<base.sum()-1e-7:
                e.x=y; e.fit=fit; e.T=TT; e.fr=ff; na+=1; since+=1; k=rep.split()[0]+rep.split()[4]; st[k]=st.get(k,0)+1
                if tot<best-1e-9: best=tot; bx=y.copy(); nb+=1; np.savez('data/best_%s.npz'%run,x=bx,f=best,arch=ARCH)
                e.A[s]=acts(y,s)
                if since>=15: since=0; e.cov()
                break   # remaining proposals were built on the old parent
        if time.time()-last>verbose: last=time.time(); print('%.0fs screens %d full %d accepted %d best %.6f (cur %.6f) %s'%(last-n0,np_,nc,na,best,e.fit.mean(),st),flush=True); lg.flush()
    np.savez('data/best_%s.npz'%run,x=bx,f=best,arch=ARCH); lg.flush(); print('final %.6f screens %d full %d accepted %d'%(best,np_,nc,na),np.round(e.fit,3),flush=True); return bx,best
Edit.sens=np.ones(30)
if __name__=='__main__':
    rv.arch(ARCH); x=np.load(sys.argv[1])['x'].astype(np.float32); rv.features(x); Tr=np.load('data/beam_ref.npy') if os.path.exists('data/beam_ref.npy') else None; climb(x,sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),Tref=Tr)
