"""Secondary orbital check using SciPy, not ESA's Heyoka/PyKEP evaluator."""
import math
import numpy as np
from scipy.integrate import solve_ivp
from logistics import trajectory_arithmetic, unpack
L=3.84405e8; T=3.7567696752e5; V=L/T
GE=398600435507000.; GM=4902800118000.; MU=GM/(GE+GM)
MS=1.32712440041279419e20/(GE+GM); R=388.811143; O=-.925195985
def rhs(t,s):
    x,y,z,u,v,w=s
    co,si=math.cos(O*t),math.sin(O*t)
    a=x+MU;b=x-1+MU;c=x-R*co;d=y-R*si
    k1=(1-MU)/(a*a+y*y+z*z)**1.5;k2=MU/(b*b+y*y+z*z)**1.5;k3=MS/(c*c+d*d+z*z)**1.5
    return (u,v,w,2*v+x-k1*a-k2*b-k3*c-MS/R**2*co,-2*u+y-k1*y-k2*y-k3*d-MS/R**2*si,-(k1+k2+k3)*z)
def elements(s,moon):
    center=1-MU if moon else -MU
    r=(s[:3]-[center,0,0])*L
    v=(s[3:]+[-s[1],s[0]-center,0])*V
    g=GM if moon else GE; h=np.cross(r,v); rn=np.linalg.norm(r)
    return np.array([1/(2/rn-v@v/g)/L,np.linalg.norm(np.cross(v,h)/g-r/rn),math.acos(np.clip(h[2]/np.linalg.norm(h),-1,1))])
def earth(t,s):return (s[0]+MU)**2+s[1]**2+s[2]**2-((6378137+99000)/L)**2
def moon(t,s):return (s[0]-1+MU)**2+s[1]**2+s[2]**2-((1737400+30000)/L)**2
def check(c,x):
    rows=unpack(c,'trajectory-matching',x)
    eo=np.loadtxt(c/'official/Earth_orbits.txt',skiprows=1)[:,1:]; mo=np.loadtxt(c/'official/Moon_orbits.txt',skiprows=1)[:,1:]
    eo[:,0]/=L;mo[:,0]/=L
    maxima=np.zeros(6); violations=[]; impacts=0
    for j,row in enumerate(rows):
        e,l=map(int,row[:2]); s=row[4:10].copy();t=row[3]
        err0=np.abs(elements(s,False)-eo[e]);hits=0
        for k,dt in enumerate(row[19:]):
            s[3:]+=row[10+3*k:13+3*k];result=solve_ivp(rhs,(t,t+dt),s,method='DOP853',rtol=2.3e-14,atol=2e-15,events=(earth,moon))
            if not result.success:raise RuntimeError(result.message)
            s=result.y[:,-1];t+=dt;hits+=sum(len(a) for a in result.t_events)
        s[3:]+=row[16:19];err=np.r_[err0,np.abs(elements(s,True)-mo[l])];maxima=np.maximum(maxima,err);impacts+=hits
        if hits or np.any(err>=1e-6):violations.append(dict(row=j,errors=err.tolist(),collision_events=hits))
    return dict(method='Independent SciPy DOP853, rtol 2.3e-14, atol 2e-15; SI orbital element conversion; collision event checks',transfers=len(rows),max_orbital_element_errors=maxima.tolist(),collision_events=impacts,violations=violations,physical_feasible=not violations,derived_fitness=trajectory_arithmetic(c,x)['arithmetic_fitness'])
if __name__=='__main__':
    import json
    from common import problem_path,load_json,write_json
    from logistics import CID
    c=problem_path(CID,'trajectory-matching')
    r=check(c,load_json(c/'claude/solution.json'));write_json(c/'claude/physical-verification.json',r);print(json.dumps(r,indent=2))
