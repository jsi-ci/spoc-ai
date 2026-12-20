"""SOAP-style optimiser (Adam in the eigenbasis of the Kronecker-factored gradient covariance), numpy, per layer [W|b]."""
import numpy as np
from common import I
BL=[('WI','BIN',40,9),('WL3','BL3',40,40),('WL2',None,40,256),('WL4','BL4',40,40),('WR',None,40,40),('WO','BO',2,40)]
CBL=[('WC1','BC1',8,121),('WC2','BC2',16,128)]
class Soap:
    def __init__(s,conv=False,b1=.9,b2=.99,bp=.98,every=10,ucap=1.0): s.ucap=ucap; s.B=BL+(CBL if conv else []); s.S=[None]*len(s.B); s.t=0; s.b1,s.b2,s.bp,s.every=b1,b2,bp,every
    def step(s,x,g,lr,scale=None):
        s.t+=1
        for i,(w,b,r,c) in enumerate(s.B):
            G=g[I[w]].reshape(r,c).astype(np.float64)
            if b: G=np.concatenate([G,g[I[b]][:,None]],1)
            if s.S[i] is None: n=G.shape[1]; s.S[i]=dict(m=np.zeros_like(G),v=np.zeros_like(G),L=G@G.T,R=G.T@G,QL=np.eye(r),QR=np.eye(n),k=0)
            S=s.S[i]; S['L']+=(1-s.bp)*(G@G.T-S['L']); S['R']+=(1-s.bp)*(G.T@G-S['R'])
            if S['k']%s.every==0:
                for q,m in (('QL','L'),('QR','R')): 
                    e,Q=np.linalg.eigh(S[m]+1e-12*np.trace(S[m])*np.eye(len(S[m]))); S[q]=Q[:,::-1]
            S['k']+=1; S['m']=s.b1*S['m']+(1-s.b1)*G; gp=S['QL'].T@G@S['QR']; S['v']=s.b2*S['v']+(1-s.b2)*gp*gp
            mp=S['QL'].T@S['m']@S['QR']/(1-s.b1**S['k']); U=S['QL']@(mp/(np.sqrt(S['v']/(1-s.b2**S['k']))+1e-10))@S['QR'].T*lr*(scale.get(w,1.) if scale else 1.); un=np.sqrt((U*U).mean()); cap=s.ucap*lr; U=U*min(1.,cap/max(un,1e-12))
            if b: x[I[b]]-=U[:,-1].astype(np.float32); U=U[:,:-1]
            x[I[w]]-=U.ravel().astype(np.float32)
