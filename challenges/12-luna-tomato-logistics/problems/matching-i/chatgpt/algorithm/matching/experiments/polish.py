"""Combine independent parents and search alternating connected exchanges."""
from pool import *
r=Evolution(*sys.argv[1:3])
parents=list(loadpool(r,sys.argv[3:]))
champion=cross_pool(r,parents)
for mode,budget in [(0,5000),(1,15000),(2,30000),(1,100000)]:
    z=r.improve(champion,21987+mode+budget,budget,mode)
    if z[0]<champion[0]:
        champion=z
    if -champion[0]>(33567.6 if r.prob=='i' else 73805.6): break
