"""Small graph (eight square grids + trees): all widths 1..14 fit in 20 points, so optimise each separately."""
import sys, time
import numpy as np
from archive import Archive
from common import *

seconds = float(sys.argv[1]); seed0 = int(sys.argv[2])
A = Archive('small'); rs = np.random.default_rng(seed0); tend = time.time() + seconds
if A.load()[2] == 0:
    o = greedy_order(A.adj, seed0, 0); A.submit(o, 'min-degree', {'seed': seed0})
    o = run_sa(A, o, np.arange(1, 33), np.ones(32), 31, 1.0, .2, 5e6, seed0, 0, 20, 'SA-global', None)[0]
    o = reroot(A, o, A.n, seed0); A.submit(o, 'reroot-MCS', {'roots': A.n})
    o, prof, hv, *_ = run_sa(A, o, np.arange(1, 17), np.ones(16), 15, 3, .2, 3e8, seed0, 0, 20, 'SA-all-widths', None)
    print('init', prof[:16], hv, flush=True)
while time.time() < tend:
    t, o, c = A.load()
    w = int(rs.integers(1, 15))
    src = int(np.clip(w + rs.choice([0, 0, 0, -1, 1]), 1, 15))
    lev = [x for x in (w - 1, w, w + 1, w + 2) if x >= 1]
    prof_l = {w - 1: rs.choice([0, .1, .3]), w: 1.0, w + 1: rs.choice([0.05, .2, .5]), w + 2: rs.choice([0.02, .1, .3])}
    T0 = float(np.exp(rs.uniform(np.log(.3), np.log(3)))); it = int(rs.choice([3e7, 1e8, 3e8], p=[.5, .35, .15]))
    od, prof, hv, ws, ni, r = run_sa(A, o[src], lev, [prof_l[x] for x in lev], lev.index(w), T0, .12, it,
                                     int(rs.integers(1 << 30)), float(rs.choice([0, .03])), 20, 'SA-single-width', w,
                                     {'init_width': src})
    if ni:
        print(f'{time.time()-A.t0:.0f}s w={w} t={prof[w]} (was {t[w]}) hv={hv}', A.load()[0][:16].tolist(), flush=True)
print('final', A.load()[0][:17].tolist(), flush=True)
