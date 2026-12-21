"""LP relaxation by column generation. `python lp.py K` writes the starting duals used by bnb.py."""
import numpy as np, highspy, time, sys
n=2710;PAD=16;L=10;S=n+2*PAD
tgt=np.array(open('inst.txt').read().split('\n')[2].split(),int); sg=np.zeros(S,int); sg[PAD:PAD+n]=np.where(tgt>0,1,-1)
orb=np.fromfile('cols_orb.i32',np.int32);off=np.fromfile('cols_off.i32',np.int32);pos=np.fromfile('cols_pos.i16',np.int16).astype(np.int32)
M=len(orb); offc=np.zeros(S)
on=np.flatnonzero(sg>0); rid=-np.ones(S,int); rid[on]=np.arange(len(on))
offcost=(sg<0).astype(float)
def win(v): c=np.r_[0,np.cumsum(v)]; return c[np.minimum(np.arange(S)+L,S)]-c[:S]
Woff=win(offcost)
def red(v): W=win(v); return np.add.reduceat(W[pos],off[:-1])
# min E = sum_on(1-y)+offs ; s.t. sum x = K
def solve(K,offw=1.0,iters=60):
    h=highspy.Highs(); h.setOptionValue('output_flag',False)
    # rows: on: sum x_c + u_s >=1, u_s>=0 cost 1 ; row K
    m=len(on)
    for s in range(m): h.addRow(1.0,highspy.kHighsInf,0,[],[])
    h.addRow(-highspy.kHighsInf,float(K),0,[],[])
    for s in range(m): h.addCol(1.0,0,highspy.kHighsInf,1,[s],[1.0])
    inn=set(); t=time.time(); g0=red(sg.astype(float))
    def add(cs):
        for c in cs:
            if c in inn: continue
            inn.add(c); ss=np.concatenate([np.arange(p,p+L) for p in pos[off[c]:off[c+1]]]); r=rid[ss]; r=r[r>=0]; oc=offw*np.sum(sg[ss]<0)
            h.addCol(float(oc),0,1,len(r)+1,np.r_[r,m].astype(np.int32),np.ones(len(r)+1))
    add(np.argsort(-g0)[:3000:3]); 
    for it in range(iters):
        h.run(); sol=h.getSolution(); d=np.array(sol.row_dual); obj=h.getInfo().objective_function_value
        v=np.zeros(S); v[on]=d[:m]; v-=offw*offcost
        rc=red(v)+d[m]  # >0 => improving
        mx=rc.max(); lb=obj-K*max(mx,0)
        if it%5==0: print(K,it,'obj %.2f lb %.2f maxrc %.2f cols %d t %.0f'%(obj,lb,mx,len(inn),time.time()-t),flush=True)
        if mx<0.05: break
        idx=np.argpartition(-rc,1500)[:1500]; idx=idx[rc[idx]>0.02]; rng=np.random.default_rng(it); 
        idx=idx[np.argsort(-rc[idx])]; add(np.r_[idx[:200],rng.permutation(idx)[:200]])
    print('LP K',K,'E>=',obj,'lb',lb,'offw',offw,flush=True); return h,inn,sol
if __name__=='__main__':
    K=int(sys.argv[1]); h,inn,sol=solve(float(K),1.0,200); d=np.array(sol.row_dual); m=len(on); v=np.zeros(S); v[on]=d[:m]; v-=offcost
    np.save(f'dual_{K}.npy',v); open(f'mu{K}.txt','w').write(str(float(d[m])))
