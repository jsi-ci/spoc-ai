"""Exploration with small perturbations from population frequencies."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
r.kernel=compile_so('thermal')
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,10,11,18,18,19,26,27])
    temp=gen.choice([25,50,80,100,150])
    k=gen.choice([50,80,100,150])
    rounds=gen.choice([6000,10000,16000])
    a,b=gen.choice([.46,.48,.49]),gen.choice([.15,.20,.25])
    noise=gen.choice([0,2,5,8])
    scale=gen.choice([600,800,1000])
    fields=np.stack([q[2] for q in parents[:k]]).mean(0)
    bias=gen.choice([-35,-18,-10,5,15,20,30,40])
    prior=np.where(fields==0,-1e9,bias*fields)
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode+256*temp,prior,k=k,temperature=temp,bias=bias)
    if -r.high>=33571: break
