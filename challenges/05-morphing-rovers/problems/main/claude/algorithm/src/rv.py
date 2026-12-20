import ctypes as C, numpy as np, os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L=C.CDLL(R+'/src/librover.so')
class Opt(C.Structure): _fields_=[('conv',C.c_int),('grad',C.c_int),('fgrad',C.c_int),('beta',C.c_float),('noise',C.c_float),('lam',C.c_float),('imw',C.c_float),('disc',C.c_float),('modew',C.c_float),('trainconv',C.c_int),('pad',C.c_float),('look',C.c_int),('qw',C.c_float),('xp',C.c_int),('msup',C.c_int),('smooth',C.c_float),('store',C.c_int),('nb',C.c_int),('nq2',C.c_int)]
fp=np.ctypeslib.ndpointer(np.float32,flags='C')
L.rv_eval.restype=C.c_double; L.rv_eval.argtypes=[fp,C.POINTER(Opt),C.c_uint,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(C.c_double)]
L.rv_features.argtypes=[fp]; L.rv_arch.argtypes=[C.c_void_p]; L.rv_field.argtypes=[C.c_int]*4+[fp,fp]; L.rv_view.argtypes=[C.c_int,C.c_float,C.c_float,C.c_double,fp]
assert L.rv_load((R+'/data/maps.bin').encode())==0
NP=L.rv_np()
idx=dict(MASK=(0,484),BIN=(484,524),BC1=(524,532),BC2=(532,548),BL3=(548,588),BL4=(588,628),BO=(628,630),WI=(630,990),WC1=(990,1958),WC2=(1958,4006),WL2=(4006,14246),WL3=(14246,15846),WL4=(15846,17446),WR=(17446,19046),WO=(19046,19126))
SC=np.loadtxt(R+'/data/spoc2/morphing/coordinates.txt')[:,1:]; D0=np.hypot(*(SC[:,2:]-SC[:,:2]).T); TM=D0/11
def arch(a): L.rv_arch(np.array(a,np.int32).ctypes.data_as(C.c_void_p))
def features(x): L.rv_features(np.ascontiguousarray(x,np.float32))
class Res: pass
def ev(x,seed=0,traj=False,**k):
    o=Opt(conv=0,grad=0,fgrad=0,beta=0,noise=0,lam=0,imw=0,disc=1,modew=0,trainconv=0,pad=0,look=2,qw=0,xp=0,msup=0,smooth=0,store=0,nb=0,nq2=0); [setattr(o,a,b) for a,b in k.items()]
    r=Res(); r.fit=np.zeros(30); r.T=np.zeros(30,np.int32); r.g=np.zeros(NP,np.float32) if o.grad else None; r.tr=np.zeros((30,500,6),np.float32) if traj else None; il=C.c_double(0)
    r.f=L.rv_eval(np.ascontiguousarray(x,np.float32),C.byref(o),seed,r.g.ctypes.data if o.grad else None,r.fit.ctypes.data,r.T.ctypes.data,r.tr.ctypes.data if traj else None,C.byref(il)); r.il=il.value; return r

ip=np.ctypeslib.ndpointer(np.int32,flags='C'); L.rv_subset.argtypes=[C.c_int,ip]; L.rv_weights.argtypes=[fp]; L.rv_replay.restype=C.c_double; L.rv_replay.argtypes=[fp,C.POINTER(Opt),ip,C.c_int,fp]
def subset(ids=None): ids=np.arange(30) if ids is None else ids; L.rv_subset(len(ids),np.ascontiguousarray(ids,np.int32))
def replay(x,ids,**k):
    o=Opt(conv=0,grad=2,fgrad=0,beta=0,noise=0,lam=0,imw=0,disc=1,modew=0,trainconv=0,pad=0,look=2,qw=0,xp=0,msup=1,smooth=0,store=0,nb=0,nq2=0); [setattr(o,a,b) for a,b in k.items()]
    g=np.zeros(NP,np.float32); l=L.rv_replay(np.ascontiguousarray(x,np.float32),C.byref(o),np.ascontiguousarray(ids,np.int32),len(ids),g); return l,g
