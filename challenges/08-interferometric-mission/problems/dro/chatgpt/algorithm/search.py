"""Simulated annealing over feasible three-epoch satellite cell histories."""
import time, csv, ctypes as ct, math, sys, json, random
from pathlib import Path
import numpy as np
from scipy.spatial import HalfspaceIntersection,ConvexHull
from facets import facets
from problem import ROOT, encode, decode

class Moves:
    def __init__(self,key):
        pars=np.load(ROOT/(key+'.npz'))
        A,B,C,b=[pars[k] for k in ('A','B','C','b')]
        self.C=C
        if key=='halo':
            inv=np.linalg.inv(A[:6])
            assert np.abs(inv[3:]).sum(1).max()<10
            self.future=A[6:9]@inv
        F=facets(A,B,C,b)
        assert len(F)<=40
        H=np.vstack([C,-C])
        v=HalfspaceIntersection(np.c_[H,-np.ones(len(H))],np.zeros(6)).intersections
        grid=np.indices((21,21,21)).reshape(3,-1).T
        lo=np.where(grid==0,-1.,(grid-10)/10.5)
        hi=np.minimum(1.,(grid-9)/10.5)
        mask=np.zeros((3,21**3),'u1')
        for t in range(3):
            h=ConvexHull(v@C[3*t:3*t+3].T).equations
            mask[t]=(((lo+hi)@h[:,:3].T+2*h[:,3])<=((hi-lo)@np.abs(h[:,:3]).T+1e-10)).all(1)
        self.lib=lib=ct.CDLL(str(ROOT/'kernel.so'))
        P=ct.c_void_p
        I=ct.c_int
        lib.init.argtypes=P,I,P
        lib.init.restype=None
        lib.init(F.ctypes.data,len(F),mask.ctypes.data)
        lib.counts.argtypes=P,P
        lib.counts.restype=None
        lib.propose.argtypes=P,I,P,ct.c_double,ct.c_float,I,I,ct.c_uint64,P
        self.cnt=np.empty((3,3),np.int32)
        self.buf=np.empty(9,np.uint8)
        self.weight=(ct.c_double*3)()
    def sample(self,rng):
        while True:
            u=rng.uniform(-.99,.99,(150,6))
            y=u@self.C[:9].T
            y=y[np.max(abs(y),axis=1)<.999]
            y=y[np.min(np.abs((y*10.5+.5)%1-.5),axis=1)>.0002]
            if len(y)>=40:
                return (y[:40]*10.5+10).astype(np.uint8)
    def score(self,p):
        assert p.flags.c_contiguous and p.shape==(40,9) and p.dtype==np.uint8
        self.lib.counts(p.ctypes.data,self.cnt.ctypes.data)
        a,b,c,d,e,f,g,h,i=map(int,self.cnt.ravel())
        def val(u,v,w):
            return (2*u+1)/41/41+(2*v+1)/41/41+(2*w+1)/41/41
        return (a+b+c,d+e+f,g+h+i),-min(val(a,b,c),val(d,e,f),val(g,h,i))
    def move(self,p,index,weights,smooth,noise,force,limit,seed):
        self.weight[:]=weights
        if not self.lib.propose(p.ctypes.data,index,self.weight,smooth,noise,force,limit,seed,self.buf.ctypes.data):
            return None
        cand=p.copy()
        cand[index]=self.buf
        if self.buf[6]==21 and not self.escaped(self.buf):return None
        return cand
    def escaped(self,buf):
        g=buf[:6].astype(int)
        mid=(np.where(g==0,-1.,(g-10)/10.5)+np.minimum(1.,(g-9)/10.5))/2
        return np.abs(self.future@mid).max()>1.001

def merit(v,w,bal):
    return sum(a*b for a,b in zip(w,v))-bal*(sum(v)-3*min(v))

class History:
    def __init__(self,out,key,run,config):
        self.name=out/(key+'_'+run)
        self.file=self.name.with_suffix('.csv').open('x')
        self.rows=csv.writer(self.file,lineterminator='\n')
        self.rows.writerow(['evaluation','elapsed_s','score','pairs_0','pairs_1','pairs_2','grid'])
        self.i=0
        self.start=time.perf_counter_ns()
        self.meta=dict(key=key,run=run,start_ns=time.time_ns(),**config)
        self.best=-1
        self.name.with_suffix('.meta').write_text(json.dumps(self.meta))
    def record(self,p,v,score):
        self.i+=1
        elapsed=(time.perf_counter_ns()-self.start)/1e9
        grid=(p+65).tobytes().decode('ascii')
        self.rows.writerow([self.i,'%.9f'%elapsed,score,*v,grid])
        if min(v)>self.best:
            self.best=min(v)
            self.name.with_suffix('.best').write_text(json.dumps(dict(self.meta,evaluation=self.i,elapsed=elapsed,pairs=v,grid=grid,score=score)))
            print(self.name,self.i,round(elapsed,3),v,score,flush=True)
    def finish(self):
        self.file.close()
        self.meta.update(end_ns=time.time_ns(),evaluations=self.i)
        self.name.with_suffix('.meta').write_text(json.dumps(self.meta))

def run(key,run,seed,steps,out='runs',initial=None,weights=None,maximum=3.,minimum=.10,
        bal=.14,smooth=.009,limit=72,noise=1.6,reheat=0,escape=0):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    mv=Moves(key)
    rng=random.Random(seed)
    nr=np.random.default_rng(seed)
    w=weights or ([.76,.75,1.49] if key=='dro' else [.64,1.17,1.19])
    hist=History(out,key,str(run),dict(seed=seed,steps=steps,initial=initial,weights=w,maximum=maximum,
                         minimum=minimum,bal=bal,smooth=smooth,limit=limit,noise=noise,reheat=reheat,escape=escape))
    p=mv.sample(nr) if initial is None else decode(initial).astype('u1')
    if initial is None:
        for i in range(escape):
            p[i,6:]=21
            while not mv.escaped(p[i]):
                p[i,:6]=nr.integers(0,21,6)
    v,s=mv.score(p)
    hist.record(p,v,s)
    best=p.copy()
    bestv=v
    bestm=merit(v,w,bal)
    for it in range(steps):
        if reheat and it and it%reheat==0:
            p,v=best.copy(),bestv
        temp=maximum*(minimum/maximum)**((it%(reheat or steps))/(reheat or steps))
        index=rng.randrange(40)
        avg=sum(v)/3
        adj=[max(.15,a+max(-.25,min(.35,.008*(avg-b)))) for a,b in zip(w,v)]
        if key=='halo':
            adj[0]=max(.023,w[0]+max(-.15,min(.25,.003*(min(v[1:])+3-v[0]))))
        force=rng.choice([0,0,1,2,4,7,7])
        cand=mv.move(p,index,adj,smooth,noise*temp+.13,force,limit,1+rng.getrandbits(62))
        if cand is None:continue
        nv,s=mv.score(cand)
        hist.record(cand,nv,s)
        m=merit(nv,w,bal)
        if m>bestm:
            best=cand
            bestv=nv
            bestm=m
        diff=m-merit(v,w,bal)
        if diff>=0 or rng.random()<math.exp(diff/temp):
            p,v=cand,nv
    hist.finish()
    print('done',hist.name,hist.i,hist.best,bestv,flush=True)

if __name__=='__main__':
    run(**json.loads(sys.argv[1]))
