from common import *
el,P,C=instance('medium');N=len(C);A=angle(C);hi=C[:,0]>1e7;Tmax=172.0
def go(name,sel,hs,span,thr,mode,t0=0.0,t1=Tmax):
    I,J=[np.array(z) for z in zip(*[(i,j) for i in range(N) for j in range(N) if i!=j and sel(i,j)])]
    n=int((t1-t0)/hs);mm=int(span/hs);tab=eph_table(C,np.arange(N),t0,hs,n+mm+4);out=np.empty((len(I),n),np.float32)
    t=time.time();build_many(C,I,J,np.arange(N),tab,t0,hs,n,mm,thr,P['min_tof'],out,1e-7,mode)
    f=out<1e8;print(name,len(I),'%.1fs'%(time.time()-t),'finite %.3f med %.3f'%(f.mean(),np.median(out[f])),flush=True)
    np.savez(os.path.join(ROOT,'work',f'medium_{name}.npz'),I=I,J=J,out=out,hs=hs,thr=thr,t0=t0)
if __name__=='__main__':
    go('rH',lambda i,j:hi[i] and hi[j] and A[i,j]<10.2,0.0125,12.0,100.0,0)
    go('rL',lambda i,j:not hi[i] and not hi[j] and A[i,j]<11,0.004,0.6,100.0,0)
    go('xLH',lambda i,j:hi[i]!=hi[j] and A[i,j]<16,0.01,0.9,600.0,1)
    go('xHH',lambda i,j:hi[i] and hi[j] and A[i,j]<25,0.025,1.5,600.0,1)
