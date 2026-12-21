"""Idealised ceiling for physically valid transfers: every departure/arrival burn is tangential at periapsis with the Jacobi constant of L1
(CR3BP theoretical minimum, Sweetser 1991) and the flight takes D days; evaluator unit conventions; optimal E-L-D assignment."""
import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from model import *
from scipy.optimize import brentq
L=3.84405e8;T=3.7567696752e5;V=L/T; ME=398600435507000.0;MM=4902800118000.0;mu=MM/(MM+ME)
xl=brentq(lambda x:x-(1-mu)/(x+mu)**2+mu/(1-mu-x)**2,.7,.95); Om=lambda x,y=0,z=0:.5*(x*x+y*y)+(1-mu)/np.sqrt((x+mu)**2+y*y+z*z)+mu/np.sqrt((x-1+mu)**2+y*y+z*z); CJ=2*Om(xl); print('C_J(L1)',CJ)
def dvmin(X,prim):
    a,e,i=X.T; r=a*(1-e)/L; g=(ME if prim==0 else MM)/(L*V*V); vo=np.sqrt(g*(2/r-L/a)); xc=-mu if prim==0 else 1-mu
    # best position around the primary and in-plane prograde direction (most favourable): v_inertial = v_rot + r
    best=np.full(len(a),1e9)
    for th in np.linspace(0,2*np.pi,73):
        vr=np.sqrt(2*Om(xc+r*np.cos(th),r*np.sin(th))-CJ); best=np.minimum(best,vr+r)   # planar prograde
    # inclined orbit: |v_rot|^2=v^2+r^2-2 v r cos i  -> solve for v with cos(i)
    vr2=(best-r)**2; v=r*np.cos(i)+np.sqrt((r*np.cos(i))**2-r*r+vr2); return (v-vo)*V/1e3
D1=dvmin(E,0);D2=dvmin(M,1); print('dep min km/s',np.percentile(D1,[0,10,50,100]).round(3),'arr',np.percentile(D2,[0,50,100]).round(3))
m=5000*np.exp(-(D1[:,None]+D2[None,:])*1e3/VE)-500
for d12,dB,dA in ((0,0,0),(2,2,2),(60,20,1.6)):
    # flight-time assumption: capacity classes A (max 3.5), B (7.5), others
    dt=np.where(cls==0,dA,np.where(cls==1,dB,d12)); rate=np.minimum(W.max(1),1e9); tot=0
    for it in range(6):
        P=np.minimum(m,(200-dt)[None,:]*rate[None,:]); i,j=lsa(-P); eof=np.empty(400,int);eof[j]=i; Q=np.minimum(m[eof,np.arange(400)][:,None],(200-dt)[:,None]*W); r,c=lsa(-Q); rate=np.maximum(W[r,c],0); tot=max(tot,Q[r,c].sum())
    P=np.minimum(m,(200-dt)[None,:]*W.max(1)[None,:]); i,j=lsa(-P); print(f'flight days (others,B,A)=({d12},{dB},{dA}): relaxed bound (each orbit gets its best rate) {P[i,j].sum():.0f}, with depots matched {tot:.0f}')
dt=np.where(cls==0,1.6,np.where(cls==1,20,60)); 
for lab,xb in (('class B also at L1-energy minimum in 20 d',None),('class B at the best dV front we found (31 d, X=+0.045)',0.045),('class B at front minus 30 m/s',0.015)):
    P=np.minimum(m,(200-dt)[None,:]*np.minimum(W.max(1),1e9)[None,:])
    if xb is not None: mb=np.minimum(mass(xb),(200-31)*W.max(1)[None,:]); P[:,cls==1]=mb[:,cls==1]
    i,j=lsa(-P); v=P[i,j]; print(lab,': total %.0f'%v.sum(),'class means',[round(v[cls[j]==k].mean(),1) for k in range(4)])
