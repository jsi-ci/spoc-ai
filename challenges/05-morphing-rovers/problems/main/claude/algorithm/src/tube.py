import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from plan2 import *; from plan2 import _ex; import time
L.tube_build.restype=C.c_double; L.tube_build.argtypes=[fp,C.c_int,fp,C.c_int,C.c_float,C.c_float,C.c_int,C.c_int,C.POINTER(C.c_double)]; L.rv_beam.argtypes=[fp,C.c_int,C.c_int,C.c_float,rv.ip,fp]
def beam(x,N=200,nq=17,cell=3.):
    T=np.zeros(30,np.int32); tr=np.zeros((30,500,6),np.float32); L.rv_beam(np.ascontiguousarray(x,np.float32),N,nq,cell,T,tr); return T,tr
def build(x,pts,R=36.,h=3.,nd=48,sweeps=12):
    x=np.ascontiguousarray(x,np.float32)
    def one(s): r=C.c_double(0); p=np.ascontiguousarray(pts[s],np.float32); v=L.tube_build(x,s,p,len(p),R,h,nd,sweeps,C.byref(r)); return v,r.value
    o=np.array(list(_ex.map(one,range(30)))); return o[:,0],o[:,1]
