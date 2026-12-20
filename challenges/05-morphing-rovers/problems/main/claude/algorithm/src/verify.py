"""Score a saved solution with ESA's unmodified evaluator and check bounds."""
import sys,time,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'official')
import numpy as np, torch; torch.set_num_threads(1)
import morphing_udp_official as m
d=np.load(sys.argv[1]); x=d['x'] if hasattr(d,'files') else d
if len(x)==19126: x=np.concatenate([x.astype(np.float64),np.array(d['arch'],float)])
u=m.morphing_rover_UDP(); lb,ub=map(np.array,u.get_bounds()); print('length',len(x),'in bounds',bool(np.all(x>=lb)&np.all(x<=ub)),'ints ok',bool(np.all(x[-7:]==np.round(x[-7:]))))
t=time.time(); s,_=u.pretty(x); print('OFFICIAL SCORE %.6f  (%.1fs)'%(s[0],time.time()-t), 'fast simulator said', float(d['f']) if hasattr(d,'files') and 'f' in d.files else '')
