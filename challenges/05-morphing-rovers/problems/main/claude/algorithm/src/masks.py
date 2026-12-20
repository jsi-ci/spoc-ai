"""Alternate shortest-path planning and mask descent (a Lloyd-style loop) to find 4 good masks + routes."""
import ctypes as C, numpy as np, sys, time, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L=C.CDLL(R+'/src/libplanner.so'); fp=np.ctypeslib.ndpointer(np.float32,flags='C'); ip=np.ctypeslib.ndpointer(np.int32,flags='C'); dp=np.ctypeslib.ndpointer(np.float64,flags='C')
L.plan.restype=C.c_double; L.plan.argtypes=[fp,dp,ip,ip,C.c_int,C.c_void_p]
L.mask_grad.restype=C.c_double; L.mask_grad.argtypes=[fp,fp,C.c_int,fp,fp,ip]
L.view.argtypes=[C.c_int,C.c_int,C.c_int,C.c_double,fp]
assert L.load_maps((R+'/data/maps.bin').encode())==0
H=[2800]+[3154]*5
SC=np.loadtxt(R+'/data/spoc2/morphing/coordinates.txt')[:,1:]; D0=np.hypot(*(SC[:,2:]-SC[:,:2]).T); TM=D0/11
ML=4000
def plan(m):
    t=np.zeros(30); n=np.zeros(30,np.int32); p=np.zeros((30,ML,2),np.int32)
    s=L.plan(m.astype(np.float32),t,n,p,ML,None); return s,t,[p[i,:n[i]].copy() for i in range(30)]
def samples(paths,step=4.):
    V=[];W=[]
    for s,p in enumerate(paths):
        q=p.astype(float); d=np.hypot(*np.diff(q,axis=0).T); a=np.arctan2(np.diff(q[:,1]),np.diff(q[:,0])); cum=np.r_[0,np.cumsum(d)]
        xs=np.arange(step/2,cum[-1],step); k=np.clip(np.searchsorted(cum,xs,side='right')-1,0,len(d)-1)
        pos=q[k]+(q[k+1]-q[k])*((xs-cum[k])/d[k])[:,None]
        for (x,y),j in zip(pos,k):
            v=np.zeros(121,np.float32); L.view(s//5,H[s//5]-int(round(y)),int(round(x)),a[j],v); V.append(v); W.append(step/11/TM[s]/30)
    return np.array(V,np.float32),np.array(W,np.float32)
def descend(m,V,W,it=300,lr=0.03,K=4):
    m=m.astype(np.float32).copy(); a=np.zeros(484);b=np.zeros(484); g=np.zeros(484,np.float32); c=np.zeros(4,np.int32)
    sc=np.repeat(np.sqrt((m.reshape(4,121)**2).mean(1)),121)
    for t in range(1,it+1):
        l=L.mask_grad(V,W,len(W),m,g,c); g[K*121:]=0; G=g*sc; a=.9*a+.1*G; b=.99*b+.01*G*G
        m-=(sc*lr*(1-t/it*0.9)*(a/(1-.9**t))/(np.sqrt(b/(1-.99**t))+1e-12)).astype(np.float32)
    return m,L.mask_grad(V,W,len(W),m,g,c),c.copy()
def straight():
    return [np.round(np.linspace(s[:2],s[2:],max(2,int(d/20)))).astype(int) for s,d in zip(SC,D0)]
def init(rng,V,W,kind):
    m=np.ones((4,121),np.float32); i0=np.mgrid[0:11,0:11]; fw=(5-i0[0]).ravel(); rt=(i0[1]-5).ravel()
    if kind==0:   # flat + slopes of random orientation and magnitude
        for k in range(1,4):
            th=rng.uniform(0,2*np.pi); g=np.exp(rng.uniform(np.log(.3),np.log(3))); m[k]=1+g*(np.cos(th)*fw+np.sin(th)*rt)
    elif kind==1: # random terrain patches
        m=V[rng.choice(len(V),4,p=W/W.sum())].copy()
    else:
        for k in range(1,4):
            th=2*np.pi*(k+rng.uniform(-.3,.3))/3+rng.uniform(0,.0)+kind; g=np.exp(rng.uniform(np.log(.4),np.log(2))); m[k]=1+g*(np.cos(th)*fw+np.sin(th)*rt)
    return m.ravel()
def desc(m):
    i0=np.mgrid[0:11,0:11]; fw=(5-i0[0]).ravel(); rt=(i0[1]-5).ravel(); o=[]
    for f in m.reshape(4,121): o.append('%.2f/%.2f/%.2f'%(f.mean(),(f*fw).sum()/1210,(f*rt).sum()/1210))
    return ' '.join(o)
if __name__=='__main__':
    seed=int(sys.argv[1]); nrs=int(sys.argv[2]); outer=int(sys.argv[3]); st=int(sys.argv[4]) if len(sys.argv)>4 else 12
    import evlog; lg=evlog.Log('masks%d'%seed); L.prepare(st,3); rng=np.random.default_rng(seed); V0,W0=samples(straight(),8.); best=9; res=[]
    for r in range(nrs):
        m=init(rng,V0,W0,r%3); t0=time.time(); tr=[]; m,_,_=descend(m,V0,W0,100)
        for o in range(outer):
            s,t,p=plan(m); tr.append(s); lg.add(m,s,30,'mask_route_search','surrogate(path planner, grid %d px)'%st,'restart %d outer %d mean/fwd-slope/right-slope per mask: %s'%(r,o,desc(m)),'masks_seed%d.npz'%seed if s<best else '')
            if s<best: best=s; np.savez(R+'/data/masks_seed%d.npz'%seed,m=m,s=s)
            V,W=samples(p,8.); m,l,c=descend(m,V,W,150)
        print(r,'%.4f'%tr[-1],np.round(tr,3),desc(m),c,'%.1fs'%(time.time()-t0),'best %.4f'%best,flush=True); lg.flush()
