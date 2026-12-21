"""Layered label-setting search on (visited set, last, exceptions used) -> earliest arrival time.
Because EA is FIFO, keeping only the smallest time per label is exact; the beam only prunes labels."""
import numpy as np, numba as nb, math, time
from tables import look

@nb.njit(cache=True)
def _h(a,b,m):
    x=np.uint64(a)*np.uint64(0x9E3779B97F4A7C15); x^=x>>np.uint64(29)
    x=(x+np.uint64(b))*np.uint64(0xBF58476D1CE4E5B9); x^=x>>np.uint64(32)
    return np.int64(x&np.uint64(m))

@nb.njit(cache=True)
def ncomp(rem,last,adj,N):
    """components of the regular-leg graph induced by unvisited + last"""
    todo=rem|(np.uint64(1)<<np.uint64(last));c=0
    while todo:
        c+=1;fr=todo&(~todo+np.uint64(1));comp=fr
        while fr:
            nx=np.uint64(0);f=fr
            while f:
                b=f&(~f+np.uint64(1));f^=b
                i=0;bb=b
                # bit index
                if bb>>np.uint64(32): i+=32;bb>>=np.uint64(32)
                if bb>>np.uint64(16): i+=16;bb>>=np.uint64(16)
                if bb>>np.uint64(8): i+=8;bb>>=np.uint64(8)
                if bb>>np.uint64(4): i+=4;bb>>=np.uint64(4)
                if bb>>np.uint64(2): i+=2;bb>>=np.uint64(2)
                if bb>>np.uint64(1): i+=1
                nx|=adj[i]
            nx&=todo&~comp
            comp|=nx;fr=nx
        todo&=~comp
    return c

@nb.njit(cache=True)
def expand(mask,last,nx,t,sc,N,rid,rows,rt0,rh,xid,xrows,xt0,xh,adj,NX,cost,hm,hl,ht,hp,hb,ub):
    """hash-merge all successors; returns number of labels"""
    m=len(hm)-1;cnt=0;drop=0
    for s in range(len(mask)):
        mk=mask[s];i=last[s];ti=t[s]
        rem=(~mk)&((np.uint64(1)<<np.uint64(N))-np.uint64(1))
        for j in range(N):
            bj=np.uint64(1)<<np.uint64(j)
            if not (rem&bj): continue
            for ex in (0,1):
                if ex==0:
                    r=rid[i,j]
                    if r<0: continue
                    tj=look(rows[r],ti,rt0,rh[r])if False else _lk(rows,r,ti,rh)
                    if tj>1e8: continue
                    tr=tj
                else:
                    if nx[s]>=NX: continue
                    r=xid[i,j]
                    if r<0: continue
                    tj=_lk(xrows,r,ti,xh)
                    if tj>1e8: continue
                    if rid[i,j]>=0 and tr<=tj+1e-9: continue
                if ex==0: pass
                k2=nx[s]+ex
                if tj>ub: continue
                key=j*8+k2;nm=mk|bj
                h=_h(nm,key,m)
                while True:
                    if hl[h]<0:
                        hm[h]=nm;hl[h]=key;ht[h]=tj;hp[h]=s;hb[h]=ex;cnt+=1;break
                    if hm[h]==nm and hl[h]==key:
                        if tj<ht[h]: ht[h]=tj;hp[h]=s;hb[h]=ex
                        break
                    h=(h+1)&m
                if cnt>0.8*m: return -1
            tr=1e9
    return cnt

@nb.njit(cache=True,inline='always')
def _lk(rows,r,t,rh):
    h=rh[r];row=rows[r]
    x=t/h;k=int(x)
    if k+1>=len(row): return 1e9
    a=float(row[k])+k*h;b=float(row[k+1])+(k+1)*h
    if b>1e8: return 1e9
    if b-a<=6*h: return a+(x-k)*(b-a)
    return b

@nb.njit(cache=True)
def collect(hm,hl,ht,hp,hb,cnt,adj,N,NX,cost):
    om=np.empty(cnt,np.uint64);ol=np.empty(cnt,np.int64);ot=np.empty(cnt);op=np.empty(cnt,np.int64);ob=np.empty(cnt,np.int8);osc=np.empty(cnt)
    full=(np.uint64(1)<<np.uint64(N))-np.uint64(1);q=0
    for h in range(len(hm)):
        if hl[h]<0: continue
        rem=(~hm[h])&full;last=hl[h]>>3;k=hl[h]&7
        if rem and ncomp(rem,last,adj,N)-1>NX-k: continue
        s=ht[h];r=rem;j=0
        for j in range(N):
            if (rem>>np.uint64(j))&np.uint64(1): s+=cost[j]
        om[q]=hm[h];ol[q]=hl[h];ot[q]=ht[h];op[q]=hp[h];ob[q]=hb[h];osc[q]=s;q+=1
    return om[:q],ol[:q],ot[:q],op[:q],ob[:q],osc[:q]
