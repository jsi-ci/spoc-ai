"""Beam search over partial tours for medium/large.  State = (visited bitset, last, spare exceptions used, time).
Direction `sgn` fixes whether inclination is swept 0->180 or 180->0.  Low clusters are visited in one go."""
import numpy as np, numba as nb, math
from lsearch import lk
@nb.njit(cache=True)
def beam(tab,inc,low,clu,order,cost,W,win,NXS,seed,noise,nbr,nn,maxch,dirpen,startmask,lowwin,entry):
    """inc: directional inclination (deg, increasing along the sweep); clu: low-cluster rank 0,1,2 along the sweep (-1 high)
    order: high nodes sorted by inc; cost: potential of each unvisited node; returns best path"""
    np.random.seed(seed);N=len(inc);WD=(N+63)//64;nH=len(order)
    z1=np.empty(N,np.uint64)
    for i in range(N): z1[i]=(np.uint64(np.random.randint(1,2**31))<<np.uint64(33))^(np.uint64(np.random.randint(1,2**31))<<np.uint64(11))^np.uint64(np.random.randint(1,2**31))
    nl=np.zeros(3,np.int64)
    for i in range(N):
        if clu[i]>=0: nl[clu[i]]+=1
    B=np.zeros((W,WD),np.uint64);last=np.empty(W,np.int64);tm=np.empty(W);sp=np.zeros(W,np.int64);H=np.empty(W);hs=np.empty(W,np.uint64);fu=np.zeros(W,np.int64);lc=np.zeros((W,3),np.int64);hc=np.zeros(W,np.int64)
    B2=B.copy();last2=last.copy();tm2=tm.copy();sp2=sp.copy();H2=H.copy();hs2=hs.copy();fu2=fu.copy();lc2=lc.copy();hc2=hc.copy()
    PA=np.empty((N,W),np.int32);LA=np.empty((N,W),np.int16);tot=cost.sum();n=0
    for i in range(N):
        if not startmask[i]: continue
        B[n,i>>6]|=np.uint64(1)<<np.uint64(i&63);last[n]=i;tm[n]=0;H[n]=tot-cost[i];hs[n]=z1[i];sp[n]=0
        if clu[i]>=0: lc[n,clu[i]]=1
        else: hc[n]=1
        if order[0]==i: fu[n]=1
        LA[0,n]=i;PA[0,n]=-1;n+=1
    CM=W*maxch;cs=np.empty(CM);ct=np.empty(CM);cp=np.empty(CM,np.int32);cj=np.empty(CM,np.int16);cx=np.empty(CM,np.int8)
    HM=1
    while HM<4*W: HM*=2
    ht=np.zeros(HM,np.uint64);hu=np.empty(HM,np.int64);tmp=np.empty(maxch*4);tj=np.empty(maxch*4,np.int64);tx=np.empty(maxch*4,np.int64);sc=np.empty(maxch*4)
    for L in range(1,N):
        m=0
        for s in range(n):
            i=last[s];t=tm[s];q=0
            incl=clu[i]
            mustlow=incl>=0 and lc[s,incl]<nl[incl]
            # first unvisited high node (straggler limit)
            f=fu[s];g=f+1
            while g<nH and (B[s,order[g]>>6]>>np.uint64(order[g]&63))&np.uint64(1): g+=1
            for e in range(nn[i]):
                j=nbr[i,e]
                if (B[s,j>>6]>>np.uint64(j&63))&np.uint64(1): continue
                r=tab[5][i,j];x=tab[6][i,j];cjn=clu[j]
                if mustlow and cjn!=incl: continue
                if cjn<0 and f<nH:
                    lim=order[f] if order[f]!=j else (order[g] if g<nH else j)
                    if inc[j]-inc[lim]>win: continue
                a=1e9;ux=0
                if r>=0: a=lk(tab,r,t)
                if x>=0:
                    if r<0:
                        # altitude change (mandatory exception)
                        if cjn>=0:
                            if cjn!=1 and hc[s]<nH: continue     # last low cluster only at the very end
                            if lc[s,cjn]>0: continue
                            if cjn==0: continue
                            if cjn==1 and f<nH and inc[order[f]]<inc[j]-lowwin: continue   # stragglers must stay reachable
                        a=lk(tab,x,t)
                        if incl<0 and cjn<0:                     # high-high jump without a regular option
                            if sp[s]>=NXS: continue
                            ux=1
                    elif sp[s]<NXS and incl<0 and cjn<0:
                        c=lk(tab,x,t)
                        if c<a-0.3:
                            if q<len(tmp): tmp[q]=c;tj[q]=j;tx[q]=1;q+=1
                if a>1e8: continue
                if q<len(tmp): tmp[q]=a;tj[q]=j;tx[q]=ux;q+=1
            if q==0: continue
            for e in range(q):
                j=tj[e];v=tmp[e]+H[s]-cost[j]+dirpen[sp[s]+tx[e]]
                if clu[j]<0 and f<nH:
                    lim=order[f] if order[f]!=j else (order[g] if g<nH else j)
                    v+=0.0*max(inc[j]-inc[lim],0.0)
                if clu[j]>=0 and incl<0: v+=entry
                if noise>0: v+=noise*np.random.random()
                sc[e]=v
            if q>maxch:
                o=np.argsort(sc[:q])[:maxch]
            else: o=np.arange(q)
            for e in o:
                cs[m]=sc[e];ct[m]=tmp[e];cp[m]=s;cj[m]=tj[e];cx[m]=tx[e];m+=1
        if m==0: return last[:min(n,50)].copy(),-float(L)
        # select the best W distinct labels
        kth=min(m,int(1.6*W))
        if kth<m:
            thr=np.partition(cs[:m],kth-1)[kth-1];idx=np.where(cs[:m]<=thr)[0]
        else: idx=np.arange(m)
        idx=idx[np.argsort(cs[idx])]
        hu[:]=-1;n2=0
        for e in idx:
            s=cp[e];j=cj[e];k=sp[s]+cx[e];hv=hs[s]^z1[j];key=(hv+np.uint64(j)*np.uint64(0x9E3779B97F4A7C15))^np.uint64(k)
            u=np.int64((key^(key>>np.uint64(31)))&np.uint64(HM-1));dup=False
            while hu[u]>=0:
                if ht[u]==key:
                    dup=True
                    if ct[e]<tm2[hu[u]]:       # keep the earlier arrival (same label)
                        w=hu[u];tm2[w]=ct[e];PA[L,w]=s
                        B2[w]=B[s];B2[w,j>>6]|=np.uint64(1)<<np.uint64(j&63)
                    break
                u=(u+1)&(HM-1)
            if dup: continue
            if n2>=W: break
            ht[u]=key;hu[u]=n2;w=n2;n2+=1
            for d in range(WD): B2[w,d]=B[s,d]
            B2[w,j>>6]|=np.uint64(1)<<np.uint64(j&63);last2[w]=j;tm2[w]=ct[e];sp2[w]=k;H2[w]=H[s]-cost[j]+(entry if (clu[j]>=0 and clu[last[s]]<0) else 0.0);hs2[w]=hv
            lc2[w]=lc[s];hc2[w]=hc[s]
            if clu[j]>=0: lc2[w,clu[j]]+=1
            else: hc2[w]+=1
            f=fu[s]
            while f<nH and (B2[w,order[f]>>6]>>np.uint64(order[f]&63))&np.uint64(1): f+=1
            fu2[w]=f;LA[L,w]=j;PA[L,w]=s
        B,B2=B2,B;last,last2=last2,last;tm,tm2=tm2,tm;sp,sp2=sp2,sp;H,H2=H2,H;hs,hs2=hs2,hs;fu,fu2=fu2,fu;lc,lc2=lc2,lc;hc,hc2=hc2,hc;n=n2
    b=np.argmin(tm[:n]);v=tm[b];path=np.empty(N,np.int64)
    for L in range(N-1,-1,-1): path[L]=LA[L,b];b=PA[L,b]
    return path,v
