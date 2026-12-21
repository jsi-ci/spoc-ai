"""Turn NLP solutions into official decision-vector rows: re-propagate with the evaluator's own heyoka integrator set-up,
remove the residual miss with a tiny mid-course correction, and recompute the arrival burn. Run with the pykep-2 environment."""
import sys,os,numpy as np,time
HERE=os.path.dirname(os.path.abspath(__file__)); EVAL=os.path.join(HERE,'..','official_evaluators')
_cwd=os.getcwd(); os.chdir(EVAL)
import heyoka as hy, pykep as pk
src=open('trajectory_matching_udp.py').read(); ns={}; exec(compile(src,'official','exec'),ns); udp=ns['udp']; os.chdir(_cwd)
mu=ns['CR3BP_MU_EARTH_MOON']; L,T,V=ns['L'],ns['T'],ns['V']; mE,mM=ns['MU_EARTH'],ns['MU_MOON']; DAYnd=86400./T
_imp={'E':0,'M':0}
def _build():
    x,y,z,vx,vy,vz=hy.make_vars("x","y","z","vx","vy","vz")
    def cE(ta,t,s): _imp['E']+=1
    def cM(ta,t,s): _imp['M']+=1
    eE=hy.nt_event((x+hy.par[0])**2+y**2+z**2-(pk.EARTH_RADIUS+99000)**2/L**2,callback=cE); eM=hy.nt_event((x-1+hy.par[0])**2+y**2+z**2-(1737400.0+30000)**2/L**2,callback=cM)
    ta=hy.taylor_adaptive(ns['bcp_dyn'](),tol=1e-16,nt_events=[eE,eM]); ta.pars[:]=[mu,ns['BCP_MU_S'],ns['BCP_RHO_S'],ns['BCP_OMEGA_S']]; return ta
TA=_build()
def fly(s,t,dT):
    ta=TA; ta.time=t; ta.state[:6]=s; ta.propagate_for(dT); return np.array(ta.state[:6]),ta.time
def orb(a,e,i,Om,om,nu,g,xc):
    a=a/L; gm=g/(L**3/T**2); p=a*(1-e*e); r=p/(1+e*np.cos(nu)); u=om+nu; cu,su,cO,sO,ci,si=np.cos(u),np.sin(u),np.cos(Om),np.sin(Om),np.cos(i),np.sin(i); k=np.sqrt(gm/p)
    x,y,z=r*(cO*cu-sO*su*ci),r*(sO*cu+cO*su*ci),r*su*si; A,B=-(su+e*np.sin(om)),cu+e*np.cos(om)
    vx,vy,vz=k*(A*cO-B*sO*ci),k*(A*sO+B*cO*ci),k*B*si; return np.array([x+xc,y,z,vx+y,vy-x,vz])
def vel_on_orbit(r,vguess,a,e,i,g):
    """inertial velocity at relative position r (nd) on an orbit with elements a,e,i closest to vguess"""
    a=a/L; gm=g/(L**3/T**2); R=np.linalg.norm(r); h=np.sqrt(gm*a*(1-e*e)); vt=h/R; v2=gm*(2/R-1/a); vr2=v2-vt*vt; vr=np.sqrt(max(vr2,0))*np.sign(r@vguess if abs(r@vguess)>0 else 1)
    rh=r/R; hg=np.cross(r,vguess); hg/=np.linalg.norm(hg); best=None
    # unit normals n perpendicular to rh with n_z=cos i
    e1=np.array([0,0,1.])-rh[2]*rh; ne=np.linalg.norm(e1)
    if ne<1e-12: n=hg
    else:
        e1/=ne; e2=np.cross(rh,e1); c=np.cos(i)/ne; c=min(1,max(-1,c)); s=np.sqrt(1-c*c); c1=c*e1+s*e2; c2=c*e1-s*e2; n=c1 if c1@hg>c2@hg else c2
    return vr*rh+vt*np.cross(n,rh)
def _newton(state,t,dT,v,target,it=10,tol=3e-10):
    """adjust velocity v (nd) at 'state' so that the propagated position equals target"""
    v=v.copy(); bestm=1e9
    for k in range(it):
        def end(d): q=state.copy(); q[3:]=d; return fly(q,t,dT)[0]
        f=end(v); m=f[:3]-target; nm=np.linalg.norm(m)
        if nm<bestm: bestm=nm; bv=v.copy()
        if nm<tol or not np.isfinite(nm): break
        h=max(1e-11,min(1e-7,1e-3*nm)) if nm<1e-3 else 1e-7
        J=np.array([(end(v+h*np.eye(3)[j])[:3]-end(v-h*np.eye(3)[j])[:3])/(2*h) for j in range(3)]).T
        v=v-np.linalg.solve(J,m)
    return bv,bestm
def finalize(e,l,qE,qM,dv0,dv1,dv2,t0,T1,T2,nimp,nodes=None):
    """nodes: list of (fraction, state) interior nodes of a 2-impulse arc, used to split the sensitivity"""
    aE,eE,iE=udp.earth_data[e]; aM,eM,iM=udp.moon_data[l]; s0=orb(aE,eE,iE,*qE,mE,-mu); sT=orb(aM,eM,iM,*qM,mM,1-mu); best=None
    if nimp==2:
        nodes=[(f,x) for f,x in (nodes or []) if 0.1<f<0.95] or [(0.5,None)]
        order=sorted(nodes,key=lambda n:abs(n[0]-0.6))[:5]; opts=[(f*T1,(1-f)*T1,x,np.zeros(3)) for f,x in order]
    else: opts=[(T1,T2,None if nodes is None else nodes[0][1],np.array(dv1,float))]
    for A,B,xm,d1 in opts:
        try:
            v0=s0[3:]+dv0; m1=0
            if xm is not None: v0,m1=_newton(s0,t0,A,v0,xm[:3])
            s=s0.copy(); s[3:]=v0; X1,t1=fly(s,t0,A); vg1=(xm[3:] if xm is not None else X1[3:]+d1); v1,miss=_newton(X1,t1,B,vg1,sT[:3])
            c=(miss*L,np.linalg.norm(v1-X1[3:]),A,B,v0,v1,X1,t1)
        except np.linalg.LinAlgError: continue
        if best is None or (c[0]<0.3 and (best[0]>0.3 or c[1]<best[1])) or (best[0]>0.3 and c[0]<best[0]): best=c
        if nimp==2 and c[0]<0.2 and c[1]*V<1e-3: break
    miss,_,T1,T2,v0,v1,X1,t1=best; _imp['E']=_imp['M']=0; dv0=v0-s0[3:]; s=s0.copy(); s[3:]+=dv0; X1,t1=fly(s,t0,T1); dv1=v1-X1[3:]; q=X1.copy(); q[3:]+=dv1; f,_=fly(q,t1,T2)
    r=f[:3]-np.array([1-mu,0,0]); vrel=np.array([f[3]-f[1],f[4]+r[0],f[5]]); vg=np.array([sT[3]-sT[1],sT[4]+sT[0]-(1-mu),sT[5]]); vt=vel_on_orbit(r,vg,aM,eM,iM,mM); dv2=vt-vrel
    return [e,l,-1,t0,*s0,*dv0,*dv1,*dv2,T1,T2],miss,(_imp['E'],_imp['M'])
def check(row,d=0):
    res=udp._validate_transfer(int(row[0]),int(row[1]),row[3],[list(row[4:7]),list(row[7:10])],[list(row[10:13]),list(row[13:16]),list(row[16:19])],[row[19],row[20]]); return res
def pnodes(p):
    na,nb=int(p[28]),int(p[29]); y=np.array([float(x) for x in p[30:30+7*(na+nb)]]).reshape(-1,7)
    return [(z[0],z[1:]) for z in (y[:na] if int(p[9])==2 else y[na:na+1])]
def read(fn):
    out={}
    for ln in open(fn):
        p=ln.split(); e,l=int(p[0]),int(p[1])
        if e<0: continue
        v=[float(x) for x in p[9:9+4+15]]; out.setdefault((e,l),[]).append((float(p[2]),int(v[0]),v[1],v[2],v[3],v[4:7],v[7:10],np.array(v[10:13]),np.array(v[13:16]),np.array(v[16:19]),pnodes(p)))
    return out
