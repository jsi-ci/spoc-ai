"""Estimate edge biases from differences between elite and broader populations."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
div=[]
for rec in parents:
    if all(np.count_nonzero(rec[2]!=p[2])>500 for p in div): div.append(rec)
    if len(div)>=200: break
freqs={k:np.stack([p[2] for p in div[:k]]).mean(0) for k in (3,5,10,20,40,80,120,160,200)}
r.kernel=compile_so('thermal')
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,10,11,18,19,26,27])
    temp=gen.choice([25,40,60,90,120,150])
    k=gen.choice([80,120,160,200])
    top=gen.choice([3,5,10,20,40])
    rounds=gen.choice([5500,7500,10000,14000])
    a,b=gen.choice([.46,.48,.49]),gen.choice([.12,.15,.20])
    noise=gen.choice([0,5,8,12])
    scale=gen.choice([500,600,800])
    contrast=gen.choice([25,40,55,80,120,160])
    bias=gen.choice([-70,-50,-30,-20,0,20])
    prior=np.where(freqs[k]==0,-1e9,bias*freqs[k]+contrast*(freqs[top]-freqs[k]))
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode+256*temp,prior,k=k,temperature=temp,bias=bias,contrast=contrast,top=top)
    if -r.high>=33568: break
