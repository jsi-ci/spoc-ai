from pool import *
import random
r=Evolution(*sys.argv[1:3])
p=sys.argv[1]
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[4:]))
for j in range(120):
    k=gen.choice([15,23,37,48,64])
    fields=np.stack([q[2] for q in parents[:k]]).mean(0)
    bias=gen.choice([0,5,20,45,75])
    prior=np.where(fields==0,-1e9,bias*fields)
    mode=gen.choice([2,3,4,5,10,11,12,13])
    rounds=gen.choice([1700,2200,3200,4500])
    noise=gen.choice([0,2,7,10])
    a,b=gen.choice([.42,.47,.49]),gen.choice([.22,.28,.32,.38])
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,800,mode,prior,k=k,bias=bias)
    if v<parents[19][0]:
        parents.append((v,r.tag+'#'+str(r.number),x))
        parents.sort(key=lambda t:(t[0],t[1]))
