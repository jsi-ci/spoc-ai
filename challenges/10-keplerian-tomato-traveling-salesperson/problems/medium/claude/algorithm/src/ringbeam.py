"""Beam search with a phase-sweep rule inside each cluster.
Cluster nodes lie on a ring; after entering a cluster at some node the ring is swept once in direction d, and no
node may be skipped by more than `cw[c]` degrees of (drift-corrected) phase.  Chain nodes obey an inclination window."""
import numpy as np, numba as nb, math
from lsearch import lk
def ring_tables(C,nodes,members,te,D):
    """KEY[c][2*start+d][local]=sweep coordinate (deg) of each member for a sweep started at `start`"""
    out=[];srt=[]
    w=lambda i,t:np.degrees(0.0)  # placeholder
    for c,(m,t0,d0) in enumerate(zip(members,te,D)):
        g=nodes[m];n=len(g);K=np.zeros((2*n,n));
        if n==0: out.append(np.zeros((2,1)));srt.append(np.zeros((2,1),np.int64));continue
        nm=C[g,2].mean();lam=lambda t:np.degrees(ARGP[g]+C[g,3]+C[g,2]*t-nm*t)
        base=lam(t0)
        for s in range(n):
            for d in(0,1):
                sg=1 if d==0 else -1;k=np.mod(sg*(base-base[s]),360.0)
                for _ in range(4): k=np.mod(sg*(lam(t0+k/360*d0)-base[s])+1e-9,360.0)
                k[s]=-1e-6;K[2*s+d]=k
        out.append(K);srt.append(np.argsort(K,axis=1))
    return out,srt
ARGP=None
@nb.njit(cache=True)
def rbeam(tab,inc,low,grp,loc,order,cost,W,win,cw,KEY,SRT,csz,seed,noise,nbr,nn,maxch,startc,lowwin,entry,s_en,lp,start_node=-1,t_start=0.0):
    """grp: cluster id 0..5 (0,1,2 low clusters along the sweep, 3,4,5 high clusters), -1 chain"""
    np.random.seed(seed);N=len(inc);WD=(N+63)//64;nH=len(order)
    z1=np.empty(N,np.uint64)
    for i in range(N): z1[i]=(np.uint64(np.random.randint(1,2**31))<<np.uint64(33))^(np.uint64(np.random.randint(1,2**31))<<np.uint64(11))^np.uint64(np.random.randint(1,2**31))
    B=np.zeros((W,WD),np.uint64);last=np.empty(W,np.int64);tm=np.empty(W);H=np.empty(W);hs=np.empty(W,np.uint64);fu=np.zeros(W,np.int64)
    en=np.full((W,6),-1,np.int64);pt=np.zeros((W,6),np.int64);ct_=np.zeros((W,6),np.int64);hc=np.zeros(W,np.int64)
    B2=B.copy();last2=last.copy();tm2=tm.copy();H2=H.copy();hs2=hs.copy();fu2=fu.copy();en2=en.copy();pt2=pt.copy();ct2=ct_.copy();hc2=hc.copy()
    PA=np.empty((N,W),np.int32);LA=np.empty((N,W),np.int16);tot=cost.sum();n=0
    if start_node>=0:      # continue from a fixed node/time (start_node counts as visited)
        i=start_node
        for d in (0,1):    # both sweep directions
            if d==1 and grp[i]<0: break
            B[d,i>>6]|=np.uint64(1)<<np.uint64(i&63);last[d]=i;tm[d]=t_start;H[d]=tot-cost[i];hs[d]=z1[i]^np.uint64(d*7919)
            if not low[i]: hc[d]=1
            if order[0]==i: fu[d]=1
            if grp[i]>=0: en[d,grp[i]]=2*loc[i]+d;pt[d,grp[i]]=1;ct_[d,grp[i]]=1
            LA[0,d]=i;PA[0,d]=-1;n=d+1
    for i in range(N):
        if start_node>=0 or grp[i]!=startc or n+2>W: continue
        for d in (0,1):
            for w_ in range(WD): B[n,w_]=0
            B[n,i>>6]|=np.uint64(1)<<np.uint64(i&63);last[n]=i;tm[n]=0;H[n]=tot-cost[i];hs[n]=z1[i];en[n,startc]=2*loc[i]+d;pt[n,startc]=1;ct_[n,startc]=1
            if not low[i]: hc[n]=1
            LA[0,n]=i;PA[0,n]=-1;n+=1
    CM=W*maxch;cs=np.empty(CM);ct=np.empty(CM);cp=np.empty(CM,np.int32);cj=np.empty(CM,np.int16);cd=np.empty(CM,np.int8)
    HM=1
    while HM<4*W: HM*=2
    ht=np.zeros(HM,np.uint64);hu=np.empty(HM,np.int64);Q=2048;tmp=np.empty(Q);tj=np.empty(Q,np.int64);td=np.empty(Q,np.int64);sc=np.empty(Q)
    for L in range(1,N):
        m=0
        for s in range(n):
            i=last[s];t=tm[s];q=0;gi=grp[i];lowi=low[i]
            mustlow=lowi and ct_[s,gi]<csz[gi]
            f=fu[s];g=f+1
            while g<nH and (B[s,order[g]>>6]>>np.uint64(order[g]&63))&np.uint64(1): g+=1
            for e in range(nn[i]):
                j=nbr[i,e]
                if (B[s,j>>6]>>np.uint64(j&63))&np.uint64(1): continue
                r=tab[5][i,j];x=tab[6][i,j];gj=grp[j]
                if mustlow and gj!=gi: continue
                if not low[j] and f<nH:
                    lim=order[f] if order[f]!=j else (order[g] if g<nH else j)
                    if inc[j]-inc[lim]>(win if grp[j]<0 else 14.0): continue
                ent=False
                if gj>=0:
                    if en[s,gj]<0: ent=True
                    else:
                        ee=en[s,gj];pp=pt[s,gj];lj=loc[j]
                        kk=KEY[gj,ee,lj]
                        if pp<csz[gj]:
                            u=SRT[gj,ee,pp]
                            if u==lj and pp+1<csz[gj]:
                                pp+=1   # next unvisited after j itself
                                # (visited ones after the pointer are skipped lazily)
                                u=SRT[gj,ee,pp]
                                if KEY[gj,ee,u]<kk: u=lj
                            if kk-KEY[gj,ee,u]>cw[gj] and kk<360-cw[gj]*0.4: continue
                if low[j]!=lowi:
                    if low[j]:
                        if gj==0 or not ent: continue
                        if gj==2 and hc[s]<nH-4: continue
                        if gj==1 and f<nH and inc[order[f]]<inc[j]-lowwin: continue
                    if x<0: continue
                    a=lk(tab,x,t)
                else:
                    if r<0: continue
                    a=lk(tab,r,t)
                if a>1e8 or q+2>=Q: continue
                if ent:
                    for d in (0,1): tmp[q]=a;tj[q]=j;td[q]=d;q+=1
                else: tmp[q]=a;tj[q]=j;td[q]=0;q+=1
            if q==0: continue
            for e in range(q):
                j=tj[e];v=tmp[e]+H[s]-cost[j]+lp[j]
                if low[j] and not lowi: v+=entry
                if noise>0: v+=noise*np.random.random()
                sc[e]=v
            if q>maxch: o=np.argsort(sc[:q])[:maxch]
            else: o=np.arange(q)
            for e in o: cs[m]=sc[e];ct[m]=tmp[e];cp[m]=s;cj[m]=tj[e];cd[m]=td[e];m+=1
        if m==0:      # dead end: hand back the best partial tour, the caller inserts the rest
            b=np.argmin(tm[:n]+H[:n]);path=np.empty(L,np.int64)
            for q_ in range(L-1,-1,-1): path[q_]=LA[q_,b];b=PA[q_,b]
            return path,-float(L)
        kth=min(m,int(1.7*W))
        if kth<m: thr=np.partition(cs[:m],kth-1)[kth-1];idx=np.where(cs[:m]<=thr)[0]
        else: idx=np.arange(m)
        idx=idx[np.argsort(cs[idx])];hu[:]=-1;n2=0
        for e in idx:
            s=cp[e];j=cj[e];hv=hs[s]^z1[j];gj=grp[j];new=gj>=0 and en[s,gj]<0
            key=(hv+np.uint64(j)*np.uint64(0x9E3779B97F4A7C15))^np.uint64(cd[e] if new else 0)
            u=np.int64((key^(key>>np.uint64(31)))&np.uint64(HM-1));dup=False
            while hu[u]>=0:
                if ht[u]==key: dup=True;break
                u=(u+1)&(HM-1)
            if dup:
                w=hu[u]
                if not (ct[e]<tm2[w]-1e-12): continue
            else:
                if n2>=W: break
                ht[u]=key;hu[u]=n2;w=n2;n2+=1
            for d in range(WD): B2[w,d]=B[s,d]
            B2[w,j>>6]|=np.uint64(1)<<np.uint64(j&63);last2[w]=j;tm2[w]=ct[e];H2[w]=H[s]-cost[j]+(entry if (low[j] and not low[last[s]]) else 0.0);hs2[w]=hv
            for d in range(6): en2[w,d]=en[s,d];pt2[w,d]=pt[s,d];ct2[w,d]=ct_[s,d]
            hc2[w]=hc[s]+(0 if low[j] else 1)
            if gj>=0:
                ct2[w,gj]+=1
                if new: en2[w,gj]=2*loc[j]+cd[e];pt2[w,gj]=0
                ee=en2[w,gj];pp=pt2[w,gj]
                while pp<csz[gj]:
                    v_=s_en[gj,SRT[gj,ee,pp]]
                    if (B2[w,v_>>6]>>np.uint64(v_&63))&np.uint64(1): pp+=1
                    else: break
                pt2[w,gj]=pp
            f=fu[s]
            while f<nH and (B2[w,order[f]>>6]>>np.uint64(order[f]&63))&np.uint64(1): f+=1
            fu2[w]=f;LA[L,w]=j;PA[L,w]=s
        B,B2=B2,B;last,last2=last2,last;tm,tm2=tm2,tm;H,H2=H2,H;hs,hs2=hs2,hs;fu,fu2=fu2,fu;en,en2=en2,en;pt,pt2=pt2,pt;ct_,ct2=ct2,ct_;hc,hc2=hc2,hc;n=n2
    b=np.argmin(tm[:n]);v=tm[b];path=np.empty(N,np.int64)
    for L in range(N-1,-1,-1): path[L]=LA[L,b];b=PA[L,b]
    return path,v

@nb.njit(cache=True)
def held_karp(c,iters,step0):
    """subgradient ascent on the 1-tree bound for the symmetrised leg-time matrix; returns node potentials pi"""
    n=len(c);pi=np.zeros(n);bestw=-1e18;bp=pi.copy();deg=np.zeros(n);prev=np.zeros(n)
    for it in range(iters):
        key=np.full(n,1e18);par=np.full(n,-1,np.int64);inn=np.zeros(n,np.bool_);key[0]=0;w=0.0;deg[:]=0
        for _ in range(n):
            u=-1;b=1e19
            for i in range(n):
                if not inn[i] and key[i]<b: b=key[i];u=i
            inn[u]=True
            if par[u]>=0: w+=b;deg[u]+=1;deg[par[u]]+=1
            for v in range(n):
                if not inn[v]:
                    d=c[u,v]+pi[u]+pi[v]
                    if d<key[v]: key[v]=d;par[v]=u
        w-=2*pi.sum()
        if w>bestw: bestw=w;bp[:]=pi
        st=step0*(1-it/iters)
        for i in range(n):
            g=deg[i]-2;pi[i]+=st*(0.7*g+0.3*prev[i]);prev[i]=g
    return bp,bestw
