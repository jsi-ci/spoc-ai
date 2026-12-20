from pool import *
import random
r=Evolution(*sys.argv[1:3])
p=sys.argv[1]
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
leader=parents[0]
print('init',leader[:2])
for j in range(int(sys.argv[4])):
    mode=32+gen.choice([2,3,4,5,10,11,12,13,8,9])
    k=gen.choice([10,16,30,45,75,120])
    rounds=gen.choice([850,1500,2400,3700])
    a,b=gen.choice([.42,.47,.49]),gen.choice([.20,.26,.33])
    noise=gen.choice([0,2,5,8,20])
    scale=gen.choice([650,800,1200])
    shift=gen.choice([30,60,100,150,230,350])
    prev=np.maximum.reduce([q[2] for q in parents[:k]])
    prior=np.where(prev|leader[2],np.float32(shift)*leader[2],np.float32(-1e9))
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode,prior,shift=shift,parent=leader[1],k=k)
    trial=(v,r.tag+'#'+str(r.number),x)
    if v<leader[0]: leader=trial
    elif v<leader[0]+30 and not np.array_equal(x,leader[2]):
        champion=r.merge(leader,trial)
        if champion[0]<leader[0]: leader=champion
    if -r.high>=(33571 if p=='i' else 73813): break
