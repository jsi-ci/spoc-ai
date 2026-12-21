"""Independent check of the delivered solutions.
 1. unmodified official evaluator (fitness, bounds);
 2. every leg is flown: the Lambert departure velocity returned by pykep is integrated numerically (DOP853, two-body)
    and must hit the target tomato; delta-v is recomputed from the integrated end state.
usage: python verify.py            (needs pykep 2.x, numpy, scipy; does not use the optimiser's own code)"""
import json,os,sys,importlib
import numpy as np, pykep as pk
from scipy.integrate import solve_ivp
R=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(R,'official'))
def fly(r,v,T,mu):
    s=solve_ivp(lambda t,y:np.concatenate((y[3:],-mu*y[:3]/np.dot(y[:3],y[:3])**1.5)),(0,T),np.concatenate((r,v)),method='DOP853',rtol=1e-12,atol=1e-6);return s.y[:3,-1],s.y[3:,-1]
def leg(u,i,j,t,tof,mu):
    r1,v1=map(np.array,u.tomatoes[i].eph(t));r2,v2=map(np.array,u.tomatoes[j].eph(t+tof));best=None
    for cw in(False,True):
        l=pk.lambert_problem(r1,r2,tof*pk.DAY2SEC,mu,cw,20)
        for a,b in zip(l.get_v1(),l.get_v2()):
            d=np.linalg.norm(np.array(a)-v1)+np.linalg.norm(np.array(b)-v2)
            if best is None or d<best[0]: best=(d,np.array(a))
    r,v=fly(r1,best[1],tof*pk.DAY2SEC,mu);return best[0],np.linalg.norm(r-r2),np.linalg.norm(best[1]-v1)+np.linalg.norm(v-v2)
def main():
    ok=True
    for name in sys.argv[1:] or ('small','medium','large'):
        m=importlib.import_module('evaluator_'+name);u=m.udp;x=np.array(json.load(open(os.path.join(R,name,'solution.json')))['decisionVector']);n=u.n_tomatoes;f=u.fitness(x);lb,ub=u.get_bounds()
        inb=all(a<=b<=c for a,b,c in zip(lb,x,ub));feas=inb and f[1]==0 and f[2]==0 and f[3]==0 and f[4]<=0
        t,tf,p=x[:n-1],x[n-1:2*n-2],x[2*n-2:].astype(int);L=[leg(u,int(p[k]),int(p[k+1]),t[k],tf[k],m.MU_MOON) for k in range(n-1)]
        miss=max(a[1] for a in L);fl=np.array([a[2] for a in L]);nx=int((fl>u.dv_threshold+1e-3).sum());real=miss<1000 and fl.max()<=u.dv_threshold_exception+1e-3 and nx<=u.n_dv_exception
        gap=(t[1:]-(t[:-1]+tf[:-1])).min();print(f'{name:7s} score {f[0]:.9f} d | official feasible: {feas} | flown legs: worst miss {miss:.3f} m, legs above 100 m/s: {nx}/{u.n_dv_exception}, max dv {fl.max():.3f} m/s, min wait {gap*86400:.2e} s | physically valid: {real}')
        ok&=feas and real
    print('ALL OK' if ok else 'PROBLEM');return 0 if ok else 1
if __name__=='__main__': sys.exit(main())
