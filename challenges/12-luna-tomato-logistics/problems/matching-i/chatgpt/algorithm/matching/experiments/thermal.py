"""Softened BP on the incumbent population's support."""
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
    mode=gen.choice([2,3,4,10,11,12])+gen.choice([0,16])
    temp=gen.choice([50,90,150,230,350])
    k=gen.choice([65,100,150])
    rounds=gen.choice([3500,6500,10000])
    a,b=gen.choice([.44,.47,.49]),gen.choice([.18,.25,.35])
    noise=gen.choice([0,2,5])
    scale=gen.choice([550,800,1000])
    prev=np.maximum.reduce([q[2] for q in parents[:k]])
    prior=np.where(prev,np.float32(0),np.float32(-1e9))
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode+256*temp,prior,k=k,temperature=temp)
    trial=(v,r.tag+'#'+str(r.number),x)
    if v<leader[0]: leader=trial
    if -r.high>=(33571 if p=='i' else 73813): break
