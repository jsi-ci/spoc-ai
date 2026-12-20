import numpy as np, sys, os, ctypes as C
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rv, masks as PL
from rv import idx
I={k:slice(*v) for k,v in idx.items()}
ARCH=[1,1,2,2,2,2,2]  # avg pooling, tanh everywhere
def design_conv(x,seed=0):
    """Fixed zero-sum conv1 filters (slopes at several gains, curvatures) and orthogonal conv2 mixing."""
    r=np.random.default_rng(seed); a=np.mgrid[0:11,0:11].astype(float)-5; v,u=a[0],a[1]   # u right, v down
    gx=255*u/1210; gy=-255*v/1210; q=u*u-v*v; q=255*q/(q*q).sum(); c=u*v; c=255*c/(c*c).sum(); l=u*u+v*v; l=l-l.mean(); l=255*l/(l*l).sum()
    K=[gx*.8,gy*.8,gx*4,gy*4,l*25,q*25,c*25,(gx+gy)*15]
    K=np.array([k-k.mean() for k in K],np.float32); K-=K.mean((1,2),keepdims=True); x[I['WC1']]=K.ravel(); x[I['BC1']]=0
    W=np.zeros((16,8,4,4))
    for k in range(8): W[k,k]=1.2/16
    for k in range(8): z=r.normal(size=(8,4,4)); z-=z.mean((1,2),keepdims=True); W[8+k]=z/np.linalg.norm(z)*1.2
    x[I['WC2']]=W.ravel(); x[I['BC2']]=0
def init_net(masks,seed=0,rec=0.5):
    r=np.random.default_rng(seed); x=np.zeros(rv.NP,np.float32); x[I['MASK']]=masks; design_conv(x,seed)
    x[I['WI']]=r.normal(size=360)*0.8; x[I['BIN']]=r.normal(size=40)*0.5
    x[I['WL2']]=r.normal(size=10240)*0.06; x[I['WL3']]=r.normal(size=1600)/np.sqrt(40)*0.7; x[I['BL3']]=r.normal(size=40)*.1
    x[I['WL4']]=r.normal(size=1600)/np.sqrt(40)*0.8; q,_=np.linalg.qr(r.normal(size=(40,40))); x[I['WR']]=(q*rec).ravel()
    x[I['WO']]=r.normal(size=80)*0.02; x[I['BO']]=[2,0]
    return x
def fields(masks,st=8,ring=3,margin=1.15,slack=25,look=30):
    PL.L.field.restype=C.c_double; fp=PL.fp; PL.L.field.argtypes=[C.c_int,C.c_float,C.c_float,C.c_int,fp,fp]
    PL.L.prepare(st,ring); PL.L.vels.argtypes=[fp]; PL.L.vels(np.ascontiguousarray(masks,np.float32)); d=np.zeros(12,np.int32); PL.L.gdims(d.ctypes.data_as(C.c_void_p)); t=[]
    from concurrent.futures import ThreadPoolExecutor
    def one(s):
        h,w=d[2*(s//5)],d[2*(s//5)+1]; a=np.zeros(h*w,np.float32); b=np.zeros(h*w,np.float32); v=PL.L.field(s,margin,slack,look,a,b); rv.L.rv_field(s,st,int(w),int(h),a,b); return v
    with ThreadPoolExecutor(2) as e: t=list(e.map(one,range(30)))
    return np.array(t)
class Adam:
    def __init__(s,n,b1=.9,b2=.999): s.m=np.zeros(n,np.float64); s.v=np.zeros(n,np.float64); s.t=0; s.b1=b1; s.b2=b2
    def step(s,x,g,lr):
        s.t+=1; s.m+=(1-s.b1)*(g-s.m); s.v+=(1-s.b2)*(g*g-s.v); x-=(lr*(s.m/(1-s.b1**s.t))/(np.sqrt(s.v/(1-s.b2**s.t))+1e-12)).astype(np.float32)
