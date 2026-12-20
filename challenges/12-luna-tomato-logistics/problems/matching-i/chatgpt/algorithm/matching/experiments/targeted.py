"""Long, slow, mostly sign-reinforced schedules on an elite subgraph."""
from pool import *
import random
r=Evolution(*sys.argv[1:3])
p=sys.argv[1]
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
leader=parents[0]
print('init',leader[:2])
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,2,2,3,10,10,11,11,12])
    k=gen.choice([70,120,160,200])
    rounds=gen.choice([32000,46000,60000])
    a,b=gen.choice([.47,.485,.49]),gen.choice([.20,.26,.33])
    noise=gen.choice([0,2,5,8,10])
    scale=gen.choice([650,800,1000])
    prev=np.maximum.reduce([q[2] for q in parents[:k]])
    prior=np.where(prev,np.float32(0),np.float32(-1e9))
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode,prior,k=k)
    trial=(v,r.tag+'#'+str(r.number),x)
    if v<leader[0]: leader=trial
    if -r.high>=(33571 if p=='i' else 73813): break
