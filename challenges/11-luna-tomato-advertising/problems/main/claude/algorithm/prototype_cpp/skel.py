# LP bound for every combination of dense DRO orbits forced in; the other dense orbits forced out
import numpy as np, highspy, time, sys, itertools, json, pickle
from lp import *
K=float(sys.argv[1]); maxsz=int(sys.argv[2]); out=sys.argv[3]
nbx=np.diff(off); dense=(orb<188)&(nbx>=6)
g0=red(sg.astype(float)); Dorb=[int(o) for o in np.unique(orb[dense]) if g0[(orb==o)&dense].max()>=30]
print('dense orbits',[(o,int(g0[(orb==o)&dense].max()),int(nbx[(orb==o)&dense].max())) for o in Dorb],flush=True)
cl=-np.ones(M,int); 
for i,o in enumerate(Dorb): cl[(orb==o)&dense]=i
ban=dense&(cl<0); nC=len(Dorb); m=len(on)
h=highspy.Highs(); h.setOptionValue('output_flag',False)
for s in range(m): h.addRow(1.0,highspy.kHighsInf,0,[],[])
h.addRow(-highspy.kHighsInf,K,0,[],[])
for i in range(nC): h.addRow(0.0,0.0,0,[],[])
for s in range(m): h.addCol(1.0,0,highspy.kHighsInf,1,[s],[1.0])
for i in range(nC): h.addCol(1000.0,0,1,1,[m+1+i],[1.0])
inn=set()
def add(cs):
    for c in cs:
        if c in inn or ban[c]: continue
        inn.add(c); ss=np.concatenate([np.arange(p,p+L) for p in pos[off[c]:off[c+1]]]); r=rid[ss]; r=r[r>=0]; oc=np.sum(sg[ss]<0); r=list(r)+[m]+([m+1+cl[c]] if cl[c]>=0 else [])
        h.addCol(float(oc),0,1,len(r),np.array(r,np.int32),np.ones(len(r)))
add(np.argsort(-g0)[:3000:3]); add(np.flatnonzero(cl>=0)[::7])
def solveS(sub):
    for i in range(nC): b=1.0 if i in sub else 0.0; h.changeRowBounds(m+1+i,b,b)
    for it in range(200):
        h.run(); so=h.getSolution(); d=np.array(so.row_dual); ob=h.getInfo().objective_function_value
        v=np.zeros(S); v[on]=d[:m]; v-=offcost; r=red(v)+d[m]; q=cl>=0; r[q]+=d[m+1+cl[q]]; r[ban]=-99
        for i in range(nC):
            if i not in sub: r[cl==i]=-99
        mx=r.max()
        if mx<0.05: break
        idx=np.flatnonzero(r>0.02); 
        if len(idx)>1500: idx=idx[np.argpartition(-r[idx],1500)[:1500]]
        idx=idx[np.argsort(-r[idx])]; add(np.r_[idx[:200],np.random.default_rng(it).permutation(idx)[:200]])
    return ob,v,float(d[m]),{Dorb[i]:float(d[m+1+i]) for i in sub}
res=[]; t=time.time()
def run(sub):
    ob,v,mu,cd=solveS(sub); res.append((ob,[Dorb[i] for i in sub],mu,cd,v)); return ob
frontier=[()]; run(()); print('none',res[0][0],time.time()-t,flush=True)
lev=[()]
for sz in range(1,maxsz+1):
    new=[]; seen=set()
    for b in lev:
        for i in range(nC):
            s=tuple(sorted(set(b)|{i}))
            if len(s)!=sz or s in seen: continue
            seen.add(s); ob=run(s); new.append((ob,s))
    new.sort(); print('size',sz,[(round(o,1),[Dorb[i] for i in s]) for o,s in new[:14]],'t %.0f'%(time.time()-t),flush=True)
    lev=[s for o,s in new if o<new[0][0]+12][:10]
res.sort(key=lambda r:r[0]); pickle.dump(res,open(out,'wb')); print([(round(r[0],1),r[1]) for r in res[:40]])
