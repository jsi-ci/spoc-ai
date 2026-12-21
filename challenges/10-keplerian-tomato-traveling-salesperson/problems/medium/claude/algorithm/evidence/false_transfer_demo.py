"""Shows that the official evaluator accepts a transfer that does not reach its target (Small, tomato 22 -> 13)."""
import os,sys;R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path[:0]=[R,os.path.join(R,'official')]
from verify import *
import evaluator_small as m
u=m.udp;t1,t2=16.3830223861,17.4185896808;d,miss,_=leg(u,22,13,t1,t2-t1,m.MU_MOON)
print('official compute_transfer: %.3f m/s (limit 100)'%u.compute_transfer(22,13,t1,t2-t1));print('flying that solution misses tomato 13 by %.0f km'%(miss/1e3))
r1,v1=map(np.array,u.tomatoes[22].eph(t1));r2,v2=map(np.array,u.tomatoes[13].eph(t2));b=1e9
for cw in(False,True):
    l=pk.lambert_problem(r1,r2,(t2-t1)*86400,m.MU_MOON,cw,0)        # zero-revolution solutions only: these converge
    b=min(b,np.linalg.norm(np.array(l.get_v1()[0])-v1)+np.linalg.norm(np.array(l.get_v2()[0])-v2))
print('best real (zero-revolution) transfer at the same times: %.1f m/s'%b)
