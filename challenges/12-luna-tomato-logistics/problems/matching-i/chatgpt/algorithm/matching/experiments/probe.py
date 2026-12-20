"""Explore new attraction basins with partition-wise price updates."""
from pool import *
import random
def solve(tag,seed,trials):
    s=Evolution('i',tag)
    s.kernel=compile_so('probe')
    rnd=random.Random(seed)
    choose=rnd.choice
    pop=[]
    for p in loadpool(s,['comb','bias','islands','active','relax','slow','refine','soft']):
        if all(np.count_nonzero(p[2]!=t[2])>370 for t in pop):pop.append(p)
        if len(pop)==80:break
    for num in range(trials):
        steps=choose([1800,3000,6000,9500])
        mode=choose([0,8,2,34,32,1,3,33,66,72,16])+choose([0,4])
        group=pop[:choose([25,40,60,80])]
        freq=np.stack([q[2] for q in group]).mean(0)
        bias=choose([-25,-12,0,10,20,30])
        shift=choose([0,0,5,10,16,30])
        anchor=choose([0,0,1,2,3,4,5,6])
        prior=np.where(freq>0,bias*freq+shift*group[anchor][2],-1e9)
        v,x,h=s.bp(rnd.randrange(10**7),steps,choose([0,1,3,6]),choose([.52,.62,.72,.81,.9]),1,choose([38,60,85,110,135,180]),mode,prior,k=len(group),bias=bias,anchor=anchor,shift=shift,kernel='probe')
        if v< -33560:
            obj=v,tag+'#'+str(s.number),x
            for alt in pop[:4]:obj=s.merge(obj,alt)
            obj=s.improve(obj,seed+num,4000,0)
        if s.high< -33567.5641:break
    s.file.close()
if __name__=='__main__':solve(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
