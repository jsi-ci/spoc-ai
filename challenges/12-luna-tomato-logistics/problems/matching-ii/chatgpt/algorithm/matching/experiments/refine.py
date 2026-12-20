"""Refine softened schedules on the subgraph supported by elite runs."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
r.kernel=compile_so('thermal')
p=sys.argv[1]
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
leader=parents[0]
print('init',leader[:2])
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,10,11,18,18,19,26,27])
    temp=gen.choice([30,50,65,90,120,150])
    k=gen.choice([65,90,100,150])
    rounds=gen.choice([10000,16000,22000])
    a,b=gen.choice([.46,.48,.49]),gen.choice([.15,.20,.25])
    noise=gen.choice([0,2,5,8])
    scale=gen.choice([600,800,1000])
    prev=np.maximum.reduce([q[2] for q in parents[:k]])
    prior=np.where(prev,np.float32(0),np.float32(-1e9))
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode+256*temp,prior,k=k,temperature=temp)
    trial=(v,r.tag+'#'+str(r.number),x)
    if v<leader[0]: leader=trial
    if -r.high>=(33571 if p=='i' else 73813): break
