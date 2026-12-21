"""Large instance: windowed EA tables, built stage by stage.
usage: python build_large.py name kind clusterA clusterB hs span t0 t1 [maxangle]
kind: r (100 m/s) or x (600 m/s, zero-revolution); clusters are lo:hi inclination ranges prefixed by L or H"""
from common import *
def sel(el,s):
    lo,hi=map(float,s[1:].split(':'));inc=np.degrees(el[:,2]);low=el[:,0]<1e7
    return np.where((low if s[0]=='L' else ~low)&(inc>=lo)&(inc<hi))[0]
def minsep(C,ids,t0,t1,step):
    """smallest angular separation (deg) over the window, sampled"""
    ts=np.arange(t0,t1+step,step);m=np.full((len(C),len(C)),180.0,np.float32)
    for t in ts:
        R=np.array([eph(C,i,t)[:3] for i in ids]);R/=np.linalg.norm(R,axis=1)[:,None]
        a=np.degrees(np.arccos(np.clip(R@R.T,-1,1)));q=np.ix_(ids,ids);m[q]=np.minimum(m[q],a)
    return m
def build(name,kind,a,b,hs,span,t0,t1,amax=11.0,sepmax=None,chunk=4000,quiet=False):
    el,P,C=instance('large');N=len(C);A=angle(C);ia,ib=sel(el,a),sel(el,b)
    M=np.zeros((N,N),bool);M[np.ix_(ia,ib)]=True
    if not os.environ.get('ONEWAY'): M[np.ix_(ib,ia)]=True
    M&=A<amax;np.fill_diagonal(M,False)
    if sepmax: M&=minsep(C,np.union1d(ia,ib),t0,t1,0.5 if a[0]=="H" else 0.25)<sepmax
    I,J=np.where(M);n=int((t1-t0)/hs);mm=int(span/hs);ids=np.unique(np.concatenate((I,J)));ei=np.full(N,-1);ei[ids]=np.arange(len(ids))
    tab=eph_table(C,ids,t0,hs,n+mm+4);t=time.time();O=[];KI=[];KJ=[]
    for q in range(0,len(I),chunk):
        i,j=I[q:q+chunk],J[q:q+chunk];out=np.empty((len(i),n),np.float32);build_many(C,i,j,ei,tab,t0,hs,n,mm,P['dvx'] if kind=='x' else P['dv'],P['min_tof'],out,1e-6,int(kind=='x'))
        ok=(out<1e8).any(1);O.append(out[ok]);KI.append(i[ok]);KJ.append(j[ok])
    out=np.concatenate(O);f=out<1e8;print(name,'pairs',len(I),'kept',len(out),'%.0fs'%(time.time()-t),'finite %.3f med %.3f'%(f.mean(),np.median(out[f][::97])),'%.2f GB'%(out.nbytes/1e9),flush=True)
    np.savez(os.path.join(ROOT,'work',f'large_{name}.npz'),I=np.concatenate(KI),J=np.concatenate(KJ),out=out,hs=hs,thr=P['dvx'] if kind=='x' else P['dv'],t0=t0)
if __name__=='__main__':
    a=sys.argv[1:];build(a[0],a[1],a[2],a[3],*map(float,a[4:8]),float(a[8]) if len(a)>8 else 11.0,float(a[9]) if len(a)>9 else None)
