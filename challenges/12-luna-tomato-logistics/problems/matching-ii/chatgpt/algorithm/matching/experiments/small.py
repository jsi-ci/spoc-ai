"""Perturb parents and restrict the support to randomly drawn local basins."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
div=[]
for rec in parents:
    if all(np.count_nonzero(rec[2]!=p[2])>500 for p in div): div.append(rec)
    if len(div)>=80: break
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,10,11,18,18,19,26,27])
    temp=gen.choice([40,90,120,190,300])
    k=gen.choice([3,5,8,12,16,24,30])
    rounds=gen.choice([1200,2400,5000,8500])
    a,b=gen.choice([.47,.485,.49]),gen.choice([.12,.15,.20])
    noise=gen.choice([0,5,8,15,20])
    scale=gen.choice([500,600,800,1000])
    anchor=gen.choice([0,1,1,2])
    group=div[:anchor]+gen.sample(div[anchor:],min(len(div),k)-anchor)
    fields=np.stack([q[2] for q in group]).mean(0)
    bias=gen.choice([-70,-50,-30,-20,0,20])
    focus=gen.choice([0,10,20,30,40])
    prior=np.where(fields==0,-1e9,bias*fields+focus*group[0][2])
    if gen.random()<.7:
        r.kernel=compile_so('thermal')
        mode+=temp*256
    else:
        r.kernel=compile_so('kernel')
        mode%=16
        temp=0
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode,prior,k=k,temperature=temp,bias=bias,focus=focus,group=[p[1] for p in group])
    if -r.high>=33571: break
