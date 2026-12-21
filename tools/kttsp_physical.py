"""Independent two-body checks of fixed KTTSP tours, without PyKEP.

This is NOT the official evaluator. It brackets roots of the Lambert time
equation, rather than accepting unconverged iterations, then integrates the
lowest-DV valid arc. Useful to audit the reported evaluator anomaly and to
check physical feasibility separately from official acceptance.
"""
import math
import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import hyp2f1
from scipy.integrate import solve_ivp
from kttsp import FILES, decompose, input_hashes
MU=4.9048695e12
DAY=86400.
DV_TOL=1e-3
MISS_TOL=1. # metres, for numerical integration of fixed arcs


def read_instance(path):
    header=None;rows=[]
    for line in path.read_text().splitlines():
        bits=line.split()
        if not bits or bits[0]=='c':continue
        if bits[0]=='p':header=list(map(float,bits[2:]))
        else:rows.append(list(map(float,bits)))
    return header,np.asarray(rows)


def eph(row,day):
    a,e,i,O,w,M=row
    M=(M+day*DAY*math.sqrt(MU/a**3))%(2*math.pi)
    E=brentq(lambda z:z-e*math.sin(z)-M,M-e-1e-12,M+e+1e-12,xtol=1e-14)
    c,s=math.cos(E),math.sin(E);b=math.sqrt(1-e*e)
    def rz(q):return np.array([[math.cos(q),-math.sin(q),0],[math.sin(q),math.cos(q),0],[0,0,1]])
    rx=np.array([[1,0,0],[0,math.cos(i),-math.sin(i)],[0,math.sin(i),math.cos(i)]])
    rot=rz(O)@rx@rz(w)
    return rot@np.array([a*(c-e),a*b*s,0]),rot@np.array([-s,b*c,0])*math.sqrt(MU/a)/(1-e*c)


def tof(x,l,m):
    u=1-x*x;y=math.sqrt(1-l*l*u)
    if m==0 and abs(x-1)<.05:
        eta=y-l*x;s=.5*(1-l-x*eta)
        return .5*(eta**3*(4/3)*hyp2f1(3,1,2.5,s)+4*l*eta)
    if u>0:p=math.acos(max(-1,min(1,x*y+l*u)))
    else:p=math.asinh((y-x*l)*math.sqrt(-u))
    return ((p+m*math.pi)/math.sqrt(abs(u))-x+l*y)/u


def lambert(r1,v1,r2,v2,seconds):
    R1,R2=np.linalg.norm(r1),np.linalg.norm(r2)
    chord=np.linalg.norm(r2-r1);s=(R1+R2+chord)/2
    normal=np.cross(r1,r2);norm=np.linalg.norm(normal)
    if not norm>0:raise ValueError('Degenerate Lambert geometry')
    T=math.sqrt(2*MU/s**3)*seconds
    g=math.sqrt(MU*s/2);rho=(R1-R2)/chord;sig=math.sqrt(max(0,1-rho*rho))
    best=None
    for direction in (1,-1):
        l=direction*math.sqrt(max(0,1-chord/s))
        h=direction*normal/norm;ir1=r1/R1;ir2=r2/R2
        it1=np.cross(h,ir1);it2=np.cross(h,ir2)
        roots=[]
        fn=lambda x:tof(x,l,0)-T
        hi=2.
        while fn(hi)>0:hi*=2
        roots.append((0,brentq(fn,-1+1e-10,hi,xtol=1e-14)))
        for m in range(1,min(20,int(T/math.pi))+1):
            fn=lambda x:tof(x,l,m)-T
            mi=minimize_scalar(fn,bounds=(-1+1e-9,1-1e-9),method='bounded',options={'xatol':1e-13})
            if mi.fun>0:continue
            for low,high in ((-1+1e-10,mi.x),(mi.x,1-1e-10)):
                roots.append((m,brentq(fn,low,high,xtol=1e-14)))
        for m,x in roots:
            if abs(tof(x,l,m)-T)>1e-8*max(1,T):continue
            y=math.sqrt(1-l*l*(1-x*x))
            a=g*(l*y-x);b=g*rho*(l*y+x);vt=g*sig*(y+l*x)
            vdep=(a-b)/R1*ir1+vt/R1*it1;varr=-(a+b)/R2*ir2+vt/R2*it2
            dv=float(np.linalg.norm(vdep-v1)+np.linalg.norm(varr-v2))
            if best is None or dv<best[0]:best=(dv,vdep,varr,m)
    if best is None:raise ValueError('No converged Lambert arc found')
    return best


def integrate(r,v,seconds):
    # Dimensionless state reduces conditioning differences between position
    # and velocity components. Numerical propagation is independent of root solve.
    scale=np.linalg.norm(r);ts=math.sqrt(scale**3/MU);vs=scale/ts
    def rhs(t,s):
        u=s[:3];return np.r_[s[3:],-u/np.linalg.norm(u)**3]
    sol=solve_ivp(rhs,(0,seconds/ts),np.r_[r/scale,v/vs],method='DOP853',rtol=2e-13,atol=2e-14)
    if not sol.success:raise ValueError(sol.message)
    return sol.y[:3,-1]*scale,sol.y[3:,-1]*vs


def audit(c,x):
    input_hashes(c)
    file=FILES[c.name]+'.kttsp'
    h,rows=read_instance(c/'official/data/spoc4/kttsp/problems'/file)
    hg,rg=read_instance(c/'official/github'/file)
    if not np.array_equal(rows,rg):raise ValueError('Different orbital rows')
    d,f,ids=decompose(c,x);waits=[d[0]]+[dd-a-b for a,b,dd in zip(d,f,d[1:])]
    score=d[-1]+f[-1];strict_min=max(h[1],hg[1])
    schedule_ok=min(d)>=0 and min(f)>=strict_min and min(waits)>=-1e-12 and score<=min(h[2],hg[2])
    legs=[]
    for k,(i,j,t,dt) in enumerate(zip(ids,ids[1:],d,f),1):
        r1,v1=eph(rows[i],t);r2,v2=eph(rows[j],t+dt)
        dv,dep,arr,m=lambert(r1,v1,r2,v2,dt*DAY)
        rcheck,vcheck=integrate(r1,dep,dt*DAY)
        miss=float(np.linalg.norm(rcheck-r2));flown=float(np.linalg.norm(dep-v1)+np.linalg.norm(vcheck-v2))
        legs.append(dict(leg=k,from_id=i,to_id=j,departure_d=t,flight_d=dt,arrival_d=t+dt,wait_d=waits[k-1],dv_m_s=dv,flown_dv_m_s=flown,miss_m=miss,revolutions=m,exception=int(dv>h[3]+DV_TOL)))
    max_dv=max(r['dv_m_s'] for r in legs);max_flown=max(r['flown_dv_m_s'] for r in legs);miss=max(r['miss_m'] for r in legs)
    ex=[r['leg'] for r in legs if r['exception']]
    valid=schedule_ok and max(max_dv,max_flown)<=h[4]+DV_TOL and len(ex)<=int(h[5]) and miss<=MISS_TOL
    return dict(derived_fitness=score,physical_feasible=bool(valid),schedule_and_permutation_valid=bool(schedule_ok),
        targets=len(ids),decision_dimension=len(x),minimum_flight_days=min(f),minimum_flight_limit_days=strict_min,
        minimum_wait_days=min(waits[1:]),total_wait_days=sum(waits),total_flight_days=sum(f),
        exception_count=len(ex),exception_legs=ex,max_delta_v_m_s=max_dv,max_flown_delta_v_m_s=max_flown,max_position_miss_m=miss,
        max_regular_delta_v_m_s=max(r['dv_m_s'] for r in legs if not r['exception']),
        dv_tolerance_m_s=DV_TOL,position_tolerance_m=MISS_TOL,transfers=legs)

def example(c,check_official=False):
    """Fixed diagnostic reported by Claude: solve all converged Lambert roots."""
    _,rows=read_instance(c/'official/github/easy.kttsp')
    i,j,t1,t2=22,13,16.3830223861,17.4185896808
    rr,vv=eph(rows[i],t1);r2,v2=eph(rows[j],t2)
    dv,dep,arr,m=lambert(rr,vv,r2,v2,(t2-t1)*DAY)
    rcheck,_=integrate(rr,dep,(t2-t1)*DAY)
    result=dict(from_id=i,to_id=j,departure_days=t1,arrival_days=t2,minimum_converged_delta_v_m_s=dv,
                revolutions=m,position_miss_m=float(np.linalg.norm(rcheck-r2)),regular_limit_m_s=100,
                official_evaluator_executed=False,reported_official_delta_v_m_s_approximate=68)
    if check_official:
        from kttsp import official
        u,_=official(c)
        result.update(official_evaluator_executed=True,official_delta_v_m_s=float(u.compute_transfer(i,j,t1,t2-t1)))
    return result


def main():
    import argparse,json
    from common import problem_path,load_json
    from kttsp import CID,IDS
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--demo',action='store_true',help='Check the fixed reported anomalous transfer');p.add_argument('--official-demo',action='store_true',help='Also run ESA compute_transfer on that example (requires PyKEP)');p.add_argument('--problem',choices=IDS);p.add_argument('--model',choices=('chatgpt','claude','both'),default='both');a=p.parse_args()
    if a.demo or a.official_demo:
        print(json.dumps(example(problem_path(CID,'small'),a.official_demo),indent=2));return 0
    records=[]
    for pid in (a.problem,) if a.problem else IDS:
        c=problem_path(CID,pid)
        for m in ('chatgpt','claude') if a.model=='both' else (a.model,):
            r=audit(c,load_json(c/m/'solution.json'));r.pop('transfers')
            records.append(dict(problem_id=pid,model=m,**r,official_evaluator_executed=False))
    print(json.dumps(records,indent=2));return 0 if all(r['physical_feasible'] for r in records) else 1
if __name__=='__main__':raise SystemExit(main())
