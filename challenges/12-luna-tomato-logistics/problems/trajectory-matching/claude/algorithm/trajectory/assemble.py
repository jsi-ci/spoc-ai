"""Joint E-L-D assignment over all solved transfers, heyoka finalisation and official evaluation."""
import json,numpy as np
from scipy.optimize import linear_sum_assignment as lsa
import finalize as F
W=np.zeros((400,400)); 
for (a,b),w in F.udp.ltl_dict.items(): W[a,b]=w
VE=311*F.pk.G0
def cand(files):
    C={}
    for fn in files:
        for ln in open(fn):
            p=ln.split(); e,l=int(p[0]),int(p[1])
            if e<0: continue
            v=[float(x) for x in p[9:28]]; dt=(v[2]+v[3])/F.DAYnd; d0,d1,d2=np.array(v[10:13]),np.array(v[13:16]),np.array(v[16:19]); DV=(np.linalg.norm(d0)+np.linalg.norm(d2)+(np.linalg.norm(d1) if int(v[0])==3 else 0))*F.V
            if not (dt>0): continue
            C.setdefault((e,l),[]).append((5000*np.exp(-DV/VE)-500,dt,(int(v[0]),v[1],v[2],v[3],v[4:7],v[7:10],d0,d1,d2,F.pnodes(p))))
    return C
def solve(C,iters=20):
    rate=np.sort(W,axis=1)[:,-8]; best=0
    for it in range(iters):
        P=np.full((400,400),-1e4)
        for (e,l),L in C.items(): P[e,l]=max(min(m,(200-dt)*rate[l]) for m,dt,_ in L)
        i,j=lsa(-P); eof=np.empty(400,int); eof[j]=i; V=np.zeros((400,400))
        for l in range(400):
            L=C.get((eof[l],l),[]); 
            if L: V[l]=np.max([np.minimum(m,(200-dt)*W[l]) for m,dt,_ in L],axis=0)
        r,c=lsa(-(V+1e-4*np.minimum(W,60))); tot=V[r,c].sum()
        if tot>best+1e-9: best=tot; res=(eof.copy(),c.copy())
        rate=W[r,c]*(1 if it%2 else 1.0)
    return res,best
def assemble(files,out_json,log=None):
    C=cand(files); (eof,dof),tot=solve(C); rows=[]; bad=[]
    for l in range(400):
        e=int(eof[l]); L=C.get((e,l),[]); c=W[l,dof[l]]; ok=False
        for m,dt,S in sorted(L,key=lambda t:-min(t[0],(200-t[1])*c))[:4]:
            row,miss,imp=F.finalize(e,l,S[4],S[5],S[6],S[7],S[8],S[1],S[2],S[3],S[0],S[9]); row[2]=int(dof[l]); r=F.check(row)
            if r is not False and min(row[19],row[20])>=0: ok=True; rows.append([float(x) for x in row]); break
        if not ok: bad.append((e,l))
    x=np.full((400,21),-1.0); x[:len(rows)]=rows; x=x.ravel().tolist(); f=F.udp.fitness(x)[0]
    json.dump([{"decisionVector":x,"problem":"trajectory-matching","challenge":"spoc-4-luna-tomato-logistics"}],open(out_json,'w'))
    return f,len(rows),bad,min(min(r[19],r[20]) for r in rows)
