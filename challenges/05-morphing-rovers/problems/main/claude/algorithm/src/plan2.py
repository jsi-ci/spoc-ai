import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import numpy as np, ctypes as C, rv, masks as PL
from concurrent.futures import ThreadPoolExecutor
L=rv.L; fp=rv.fp; L.p2_edges.argtypes=[fp,C.c_int]; L.p2_solve.restype=C.c_double; L.p2_solve.argtypes=[C.c_int,C.c_int,C.c_float,C.c_float]; L.p2_corridor.argtypes=[C.c_float,C.c_float]
L.p2_path.argtypes=[C.c_int,C.c_int,fp,C.c_int]; L.p2_viewxy.argtypes=[C.c_int,C.c_int,C.c_int,C.c_double,fp]
ip=np.ctypeslib.ndpointer(np.int32,flags='C'); PL.L.mask_grad_fixed.restype=C.c_double; PL.L.mask_grad_fixed.argtypes=[fp,fp,ip,C.c_int,fp,fp]
_ex=ThreadPoolExecutor(2)
def setup(st=8,ring=3,ns=4): L.p2_setup(st,ring,ns)
def edges(m,K=4): L.p2_edges(np.ascontiguousarray(m,np.float32),K)
def solve(lock=1,margin=1.0,slack=0.): return np.array(list(_ex.map(lambda s:L.p2_solve(s,lock,margin,slack),range(30))))
def paths(lock=1):
    o=[]
    for s in range(30): b=np.zeros((3000,5),np.float32); n=L.p2_path(s,lock,b,3000); o.append(b[:n])
    return o
def samples(P,ns=3):
    V=[];W=[];M=[]
    for s,p in enumerate(P):
        for x,y,a,k,l in p:
            for q in range(ns):
                f=(q+.5)/ns; v=np.zeros(121,np.float32); L.p2_viewxy(s//5,int(round(x+f*l*np.cos(a))),int(round(y+f*l*np.sin(a))),float(a),v); V.append(v); W.append(l/ns/11/rv.TM[s]/30); M.append(int(k))
    return np.array(V,np.float32),np.array(W,np.float32),np.array(M,np.int32)
def descend(m,V,W,M,it=150,lr=0.02):
    m=m.astype(np.float32).copy(); a=np.zeros(484);b=np.zeros(484); g=np.zeros(484,np.float32); sc=np.repeat(np.sqrt((m.reshape(4,121)**2).mean(1)),121); l0=None
    for t in range(1,it+1):
        l=PL.L.mask_grad_fixed(V,W,M,len(W),m,g); l0=l0 or l; G=g*sc; a=.9*a+.1*G; b=.99*b+.01*G*G
        m-=(sc*lr*(1-t/it*0.9)*(a/(1-.9**t))/(np.sqrt(b/(1-.99**t))+1e-9)).astype(np.float32)
    return m,l0,l
