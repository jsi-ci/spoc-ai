"""Beam + annealing on a subset of the large instance, used to fix the time windows stage by stage."""
import sys
from solve_ls import *
from bigbeam import beam
from lsbig import *
class Sub:
    def __init__(s,tabs,nodes_sel,sgn=1):
        s.el,s.P,s.C=instance('large');inc=np.degrees(s.el[:,2]);low=s.el[:,0]<1e7
        s.nodes=np.where(nodes_sel(inc,low))[0];n=len(s.nodes);s.n=n;f=Flat(len(inc))
        if isinstance(tabs,str): f.mapped(os.path.join(ROOT,'work',tabs))
        else:
            for t in tabs: f.add(os.path.join(ROOT,'work',f'large_{t}.npz'))
            f.fin()
        q=np.ix_(s.nodes,s.nodes);f.rid=f.rid[q].copy();f.xid=f.xid[q].copy();f.tab=f.tab[:5]+(f.rid,f.xid);s.f=f
        inc=inc[s.nodes];s.low=low[s.nodes];s.inc=inc if sgn>0 else 180-inc
        s.clu=np.where(s.low,np.round(s.inc/90).astype(int),-1);o=np.where(~s.low)[0];s.order=o[np.argsort(s.inc[o])]
        med=np.full((n,n),9.0,np.float32)
        for i,j in zip(*np.where(f.rid>=0)):
            r=f.rid[i,j];x=f.D[f.off[r]:f.off[r]+f.len[r]:max(1,f.len[r]//60)];med[i,j]=np.mean(np.minimum(x,4.0))
        s.med=med;s.ms=np.sort(med,axis=0)
        s.nbr=np.zeros((n,n),np.int64);s.nn=np.zeros(n,np.int64)
        for i in range(n):
            l=[j for j in range(n) if j!=i and (f.rid[i,j]>=0 or f.xid[i,j]>=0)];s.nbr[i,:len(l)]=l;s.nn[i]=len(l)
    def beam(s,W,al,win,seed,noise,lc,ent,lw=6.0,maxch=24,start=None,kc=3):
        cost=s.ms[:kc].mean(0)*al
        cost[s.low]=s.ms[:kc].mean(0)[s.low]*lc
        return beam(s.f.tab,s.inc,s.low,s.clu,s.order,cost,W,win,0,seed,noise,s.nbr,s.nn,maxch,np.zeros(3),(s.clu==0) if start is None else start,lw,ent)
    def rings(s,te,D):
        """te,D: nominal entry time and duration for the clusters L0,L90,L180,H0,H90,H180"""
        import ringbeam as rb
        rb.ARGP=s.el[:,4]
        cc=np.round(s.inc/90).astype(int);near=np.abs(s.inc-90*cc)<2.4
        s.grp=np.where(near,cc+np.where(s.low,0,3),-1);mem=[np.where(s.grp==c)[0] for c in range(6)]
        s.csz=np.array([len(m) for m in mem]);mx=max(s.csz);s.loc=np.zeros(s.n,np.int64);s.KEY=np.zeros((6,2*mx,mx));s.SRT=np.zeros((6,2*mx,mx),np.int64);s.sen=np.zeros((6,mx),np.int64)
        K,O=rb.ring_tables(s.C,s.nodes,mem,te,D)
        for c in range(6):
            z=s.csz[c];s.loc[mem[c]]=np.arange(z);s.sen[c,:z]=mem[c]
            if z: s.KEY[c,:2*z,:z]=K[c];s.SRT[c,:2*z,:z]=O[c]
    def exempt(s,thr=2.2,k=2):
        """chain nodes that are hard to reach (k-th best mean leg time > thr) must not block the inclination window"""
        a=np.sort(np.minimum(s.med,9.0),axis=0)[k-1];b=np.sort(np.minimum(s.med,9.0),axis=1)[:,k-1]
        bad=(~s.low)&(np.maximum(a,b)>thr);o=np.where(~s.low&~bad)[0];s.order=o[np.argsort(s.inc[o])];return np.where(bad)[0]
    def hk(s,quant):
        """static leg-time matrix (a time quantile of the EA duration) -> Held-Karp node potentials"""
        from ringbeam import held_karp
        n=s.n;f=s.f;c=np.full((n,n),8.0)
        for i,j in zip(*np.where(f.rid>=0)):
            r=f.rid[i,j];x=f.D[f.off[r]:f.off[r]+f.len[r]:max(1,f.len[r]//60)];c[i,j]=np.quantile(np.minimum(x,6.0),quant)
        for i,j in zip(*np.where((f.rid<0)&(f.xid>=0))): c[i,j]=1.5
        c=np.minimum(c,c.T)*0.5+np.minimum(0.5*(c+c.T),8.0)*0.5;pi,w=held_karp(c,3000,0.05);return pi,w
    def rbeam(s,W,pi,al,win,cwL,cwH,seed,noise,ent,lw=6.0,maxch=24,startc=0,start_node=-1,t_start=0.0):
        from ringbeam import rbeam
        cost=-2*pi*al;lp=-pi*al
        return rbeam(s.f.tab,s.inc,s.low,s.grp,s.loc,s.order,cost,W,win,np.array([cwL]*3+[cwH]*3,float),s.KEY,s.SRT,s.csz,seed,noise,s.nbr,s.nn,maxch,startc,lw,ent,s.sen,lp,start_node,t_start)
def _cands(s,K=14):
    cand=np.zeros((s.n,K),np.int64);nc=np.zeros(s.n,np.int64)
    for i in range(s.n):
        x=np.minimum(s.med[i],s.med[:,i]);l=[int(j) for j in np.argsort(x)[:K] if x[j]<8.9];cand[i,:len(l)]=l;nc[i]=len(l)
    return cand,nc
Sub.cands=_cands
def _profile(s,p):
    T=np.empty(len(p));forward(s.f.tab,p,-1,-1,T);return T
Sub.profile=_profile
import copy
def _view(s,keep):
    """sub-instance on local indices `keep` that shares the big table"""
    v=copy.copy(s);keep=np.asarray(keep);v.nodes=s.nodes[keep];v.n=len(keep);q=np.ix_(keep,keep);f=copy.copy(s.f);f.N=v.n;f.rid=s.f.rid[q].copy();f.xid=s.f.xid[q].copy();f.tab=s.f.tab[:5]+(f.rid,f.xid);v.f=f
    v.inc=s.inc[keep];v.low=s.low[keep];v.clu=s.clu[keep];o=np.where(~v.low)[0];v.order=o[np.argsort(v.inc[o])];v.med=s.med[q];v.ms=np.sort(v.med,axis=0)
    v.nbr=np.zeros((v.n,v.n),np.int64);v.nn=np.zeros(v.n,np.int64)
    for i in range(v.n):
        l=np.where((f.rid[i]>=0)|(f.xid[i]>=0))[0];l=l[l!=i];v.nbr[i,:len(l)]=l;v.nn[i]=len(l)
    return v
Sub.view=_view
