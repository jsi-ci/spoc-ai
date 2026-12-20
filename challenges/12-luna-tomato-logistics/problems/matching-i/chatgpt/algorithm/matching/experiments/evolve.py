"""Explore overlapping subsets of diverse high-quality parent populations."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
r.kernel=compile_so('thermal')
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
div=[]
for rec in parents:
    if all(np.count_nonzero(rec[2]!=p[2])>500 for p in div): div.append(rec)
    if len(div)>=100: break
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,10,11,18,18,19,26,27])
    temp=gen.choice([25,50,80,100,150])
    k=gen.choice([24,32,40,50,65])
    rounds=gen.choice([6000,10000,16000,22000])
    a,b=gen.choice([.47,.485,.49]),gen.choice([.12,.15,.20])
    noise=gen.choice([0,2,5,8])
    scale=gen.choice([500,600,800,1000])
    anchor=gen.choice([0,2,5])
    group=div[:anchor]+gen.sample(div[anchor:],min(len(div),k)-anchor)
    fields=np.stack([q[2] for q in group]).mean(0)
    bias=gen.choice([-40,-30,-20,-10,0,5])
    prior=np.where(fields==0,-1e9,bias*fields)
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode+256*temp,prior,k=k,temperature=temp,bias=bias,group=[p[1] for p in group])
    if -r.high>=33571: break
