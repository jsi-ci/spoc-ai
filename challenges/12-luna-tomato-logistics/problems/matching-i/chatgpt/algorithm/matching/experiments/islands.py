"""Polish distinct local basins by network-flow recombination and swaps."""
from pool import *
r=Evolution(*sys.argv[1:3])
parents=list(loadpool(r,sys.argv[3:]))
div=[]
for rec in parents:
    if all(np.count_nonzero(rec[2]!=p[2])>350 for p in div): div.append(rec)
    if len(div)>=140: break
for i,to_polish in enumerate(div[:18]):
    leader=to_polish
    for p in div:
        if p[0]>leader[0] and p[1]!=to_polish[1]:
            leader=r.merge(leader,p)
    leader=r.improve(leader,994671+i,4000,0)
    print('BASIN',to_polish[:2],leader[:2],flush=True)
    if -leader[0]>33567.6: break
