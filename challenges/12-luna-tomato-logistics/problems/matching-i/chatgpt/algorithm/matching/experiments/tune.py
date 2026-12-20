from run import *
r=Run(*sys.argv[1:3])
for rounds in (600,1400,3000):
    for i,mode in enumerate([5,4,0,1,3,2,13,9,10,11,12,8]):
        a,b=.47,.28
        r.bp(137+i,rounds,5,a,b,800,mode)
