"""Energy/capacity model of the network and the E-L-D assignment used to pick which orbit pairs to optimise."""
import numpy as np
from scipy.optimize import linear_sum_assignment as lsa
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','official_evaluators','data','spoc4','ltl','')
W=np.loadtxt(D+'LTL.txt',skiprows=1)[:,2].reshape(400,400)
E=np.loadtxt(D+'Earth_orbits.txt',skiprows=1)[:,1:];M=np.loadtxt(D+'Moon_orbits.txt',skiprows=1)[:,1:]
muE=398600.4355;muM=4902.800118;VE=311*9.80665
def dv(X,mu,C3):
    a,e=X[:,0]/1e3,X[:,1]; rp=a*(1-e)
    return np.sqrt(2*mu/rp+C3)-np.sqrt(mu*(2/rp-1/a))
d1=dv(E,muE,-2.0); d2=dv(M,muM,0.0); geo=E[:,0]*(1-E[:,1])>3e7
rm=W.max(1); cls=np.digitize(rm,[4,9,20])
def mass(X): return 5000*np.exp(-(d1[:,None]+d2[None,:]+X)*1e3/VE)-500
iE=np.degrees(E[:,2]); f=np.minimum(iE/85,1)**1.5; lt=np.where(np.arange(400)<150,0,np.where(np.arange(400)<300,1,2))  # llo elfo circ
def fronts():
    F=[]  # list of (dt, X matrix 400x400)
    def add(dt,x0,xi): # x0 per l type (3), xi inclination penalty per type
        X=np.array(x0)[lt][None,:]+np.array(xi)[lt][None,:]*f[:,None]; F.append((dt,X))
    add(1.75,[9,1.085,9],[0,0,0]); add(2.05,[9,.89,.79],[0,0,0]); add(3,[.29,.29,.32],[.05]*3); add(4.6,[.107,.108,.140],[.05]*3)
    add(31.2,[.045,.053,.060],[.06]*3); add(40.8,[.040,.050,.065],[.07]*3); add(58.3,[-.01,-.005,.005],[.06]*3)
    add(83,[-.058,-.057,-.067],[0]*3); add(113,[-.062,-.061,-.071],[0]*3); add(140,[-.067,-.062,-.074],[0]*3); add(163,[-.074,-.063,-.074],[0]*3)
    G=[]
    for dt,x in ((4,.052),(32,-.036),(55,-.049),(65,-.067),(90,-.099),(120,-.101),(145,-.103)): G.append((dt,np.full((400,400),x)))
    return F,G
def assign(iters=8,verbose=False):
    F,G=fronts(); m1=[(dt,mass(X)) for dt,X in F]; mg=[(dt,mass(X)) for dt,X in G]
    def best(rate): # rate per l -> P[e,l]
        P=np.zeros((400,400)); DT=np.zeros((400,400))
        for S,msk in ((m1,~geo),(mg,geo)):
            for dt,m in S:
                v=np.minimum(m,(200-dt)*rate[None,:]); v=np.where(msk[:,None],v,0); u=v>P; P=np.where(u,v,P); DT=np.where(u,dt,DT)
        return P,DT
    rate=np.minimum(W.max(1),np.array([3.5,7.5,17,40])[cls]); bt=0
    for it in range(iters):
        P,DT=best(rate); i,j=lsa(-P); eof=np.empty(400,int); eof[j]=i; V=np.zeros((400,400))
        for l in range(400):
            S=mg if geo[eof[l]] else m1; V[l]=np.max([np.minimum(m[eof[l],l],(200-dt)*W[l]) for dt,m in S],axis=0)
        r,c=lsa(-(V+1e-3*np.minimum(W,60))); rate=W[r,c]; tot=V[r,c].sum()
        if tot>bt: bt=tot; res=(eof.copy(),c.copy(),V[r,c].copy())
        if verbose: print(it,round(P[i,j].sum(),1),round(tot,1),[(int((cls==k).sum()),round(V[r,c][cls==k].mean(),1),round(DT[eof,np.arange(400)][cls==k].mean(),1),round(rate[cls==k].min(),1)) for k in range(4)])
    return res+(bt,)
def write_pairs(fn):
    """choose E-L-D triples with the parametric front model; file: e l rate Dmax mode(0 min dV, 1 mid capacity, 2 capacity-limited)"""
    eof,dof,v,tot=assign()
    with open(fn,'w') as g:
        for l in range(400):
            c=W[l,dof[l]]; e=eof[l]; m=mass(-0.06)[e,l] if not geo[e] else mass(-.1)[e,l]
            Dm=200-m/c if cls[l]>=2 else (75 if cls[l]==1 else 8); g.write(f"{e} {l} {c} {min(Dm,190):.2f} {[2,1,0,0][cls[l]]}\n")
    return tot
