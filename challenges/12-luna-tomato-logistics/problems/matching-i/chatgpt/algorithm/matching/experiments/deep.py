from pool import *
import random
r=Evolution(*sys.argv[1:3])
p=sys.argv[1]
gen=random.Random(int(sys.argv[3]))
parents=list(loadpool(r,sys.argv[5:]))
leader=parents[0]
for j in range(int(sys.argv[4])):
    mode=64+gen.choice([2,3,4,5,10,11,12,13,8,9])
    if gen.random()<.25: mode+=128
    rounds=gen.choice([8000,12000,18000])
    a,b=gen.choice([.42,.47,.49]),gen.choice([.20,.26,.33])
    noise=gen.choice([0,2,5,8])
    scale=gen.choice([650,800,1200])
    shift=0
    if j%3==2:
        mode+=32
        shift=gen.choice([80,130,220,350,500])
        rounds=gen.choice([2500,6000,10000])
    v,x,h=r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode,np.float32(shift)*leader[2],shift=shift,parent=leader[1])
    if v<leader[0]:
        leader=v,r.tag+'#'+str(r.number),x
    if -r.high>=(33571 if p=='i' else 73813): break
