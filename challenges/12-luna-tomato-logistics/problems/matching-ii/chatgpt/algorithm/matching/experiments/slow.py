from run import *
import random
r=Run(*sys.argv[1:3])
p=sys.argv[1]
gen=random.Random(int(sys.argv[3]))
for j in range(int(sys.argv[4])):
    mode=gen.choice([2,3,4,5,10,11,12,13])
    rounds=gen.choice([7500,12000,18000])
    a,b=gen.choice([.42,.47,.49]),gen.choice([.20,.26,.33])
    noise=gen.choice([0,2,5,10])
    scale=gen.choice([650,800,1200])
    r.bp(gen.randint(1,10000000),rounds,noise,a,b,scale,mode)
    if -r.high>=(33571 if p=='i' else 73813): break
