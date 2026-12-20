"""Fix agreeing rows between elite, diverse parents and refill the remainder."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
div=[]
for rec in parents:
    if all(np.count_nonzero(rec[2]!=p[2])>500 for p in div): div.append(rec)
    if len(div)>=80: break
A=r.a[:,:3]+np.arange(3)*r.n
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,10,11,18,18,19,26,27])
    temp=gen.choice([40,90,120,190])
    k=gen.choice([2,2,3,4,5])
    rounds=gen.choice([850,1800,3000,6000])
    a,b=gen.choice([.47,.485,.49]),gen.choice([.12,.15,.20])
    noise=gen.choice([0,5,8,15,20])
    scale=gen.choice([500,600,800,1000])
    group=[div[0]]+gen.sample(div[1:],k-1)
    shared=np.flatnonzero(np.minimum.reduce([p[2] for p in group]))
    fraction=gen.choice([.5,.75,.9,1.])
    control=gen.randrange(10**7)
    shared=np.random.default_rng(control).choice(shared,size=int(fraction*len(shared)),replace=False)
    occupied=np.zeros(3*r.n,bool)
    occupied[A[shared]]=1
    free=~np.any(occupied[A],axis=1)
    focus=gen.choice([-15,0,10,20,30,40])
    prior=np.where(free,focus*group[0][2].astype(float),-1e9)
    prior[shared]=0
    if gen.random()<.7:
        r.kernel=compile_so('thermal')
        mode+=temp*256
    else:
        r.kernel=compile_so('kernel')
        mode%=16
        temp=0
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode,prior,k=k,temperature=temp,focus=focus,group=[p[1] for p in group],control=control,fraction=fraction)
    if -r.high>=33571: break
