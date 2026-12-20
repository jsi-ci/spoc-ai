from pool import *
r=Evolution(*sys.argv[1:3])
parents=list(loadpool(r,sys.argv[3:]))
print(len(parents),[round(x[0],3) for x in parents[:10]])
for i in [0,1,2]:
    for j in [5000,50000]:
        r.improve(parents[0],587,j,i)
