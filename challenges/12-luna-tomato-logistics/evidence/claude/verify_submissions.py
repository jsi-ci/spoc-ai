#!/usr/bin/env python3
"""Score submission files with the unmodified official evaluation code (run from official_evaluators/, which mirrors the server's data/spoc4/ltl layout).
Trajectory problem needs pykep 2.6 + heyoka (see trajectory/environment.yml)."""
import json,os,sys,time
HERE=os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE,'official_evaluators'))
for pid,udp in (('matching-i','matching_i_udp.py'),('matching-ii','matching_ii_udp.py'),('trajectory-matching','trajectory_matching_udp.py')):
    p=os.path.join(HERE,'results',f'submission_{pid}.json')
    if not os.path.exists(p): continue
    try: ns={}; exec(compile(open(udp).read(),udp,'exec'),ns)
    except ImportError as e: print(pid,'skipped:',e); continue
    sub=json.load(open(p))[0]; x=sub['decisionVector']; lo,hi=ns['udp'].get_bounds(); t=time.time(); f=ns['udp'].fitness(x)[0]
    extra=''
    if pid=='trajectory-matching':
        import numpy as np; X=np.array(x).reshape(-1,21); act=X[X[:,0]>=0]; extra=f' | transfers {len(act)}, min leg duration {min(act[:,19].min(),act[:,20].min()):.4f} (nd), max total duration {((act[:,19]+act[:,20])*3.7567696752e5/86400).max():.2f} d, bounds ok {bool(all(l<=v<=h for l,v,h in zip(lo,x,hi)))}'
    print(f"{pid}: dim {len(x)} (expected {len(lo)}), problem field '{sub['problem']}', official fitness {f:.3f}  ({time.time()-t:.1f}s){extra}",flush=True)
