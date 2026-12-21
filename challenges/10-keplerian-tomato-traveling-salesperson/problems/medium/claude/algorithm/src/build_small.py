"""Small instance: EA tables (about 9 minutes on 2 cores). Run from the package root."""
import sys,time
from common import *
os.makedirs(os.path.join(ROOT,'work'),exist_ok=True)
el,P,C=instance('small');N=len(C);A=angle(C);hi=C[:,0]>1e7;Tmax=125.0
def go(name,sel,hs,span,thr,mode):
    I,J=[np.array(z) for z in zip(*[(i,j) for i in range(N) for j in range(N) if i!=j and sel(i,j)])]
    n=int(Tmax/hs);mm=int(span/hs);tab=eph_table(C,np.arange(N),0.0,hs,n+mm+4);out=np.empty((len(I),n),np.float32)
    t=time.time();build_many(C,I,J,np.arange(N),tab,0.0,hs,n,mm,thr,P['min_tof'],out,1e-8,mode)
    f=out<1e8;print(name,len(I),'%.1fs'%(time.time()-t),'finite %.3f med %.3f'%(f.mean(),np.median(out[f])),flush=True)
    np.savez(os.path.join(ROOT,'work',f'small_{name}.npz'),I=I,J=J,out=out,hs=hs)
# flight-time caps matter: with regular flights capped at 6 days the optimum looks like 114.915 instead of 111.756,
# so regular legs are searched up to the evaluator's 20-revolution limit (38 d high orbits, 4.6 d low orbits)
go('rH',lambda i,j:hi[i] and hi[j] and A[i,j]<13,0.01,38.0,100.0,0)
go('rL',lambda i,j:not hi[i] and not hi[j] and A[i,j]<11,0.0025,4.6,100.0,0)
go('xLH',lambda i,j:hi[i]!=hi[j] and A[i,j]<40,0.005,1.3,600.0,1)
go('xLL',lambda i,j:not hi[i] and not hi[j] and A[i,j]<11,0.0025,0.3,600.0,1)
go('xHH',lambda i,j:hi[i] and hi[j] and A[i,j]<66,0.005,2.2,600.0,1)
