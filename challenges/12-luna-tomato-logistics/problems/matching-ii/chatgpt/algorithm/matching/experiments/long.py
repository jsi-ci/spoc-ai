from run import *
r=Run(*sys.argv[1:3])
p=sys.argv[1]
for j in range(10):
    for i,mode in enumerate(([2,5,4,0] if p=='i' else [0,1,8,9])):
        rounds=[2200,4000,8000,1600][j%4]
        a,b=[(.48,.28),(.44,.22),(.47,.35),(.49,.2)][j%4]
        r.bp(137+(i+4*j)*23,rounds,5,a,b,850,mode)
