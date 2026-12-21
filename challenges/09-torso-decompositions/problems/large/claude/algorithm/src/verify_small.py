"""Independent restarts for the small graph: does every lineage reach the same t(w) for w = 1..14?"""
import sys, time
import numpy as np
from archive import Archive, select
from common import *
from wsa import Quotient, run_w
A = Archive('small'); Q = Quotient(A.adj); n = A.n; tend = time.time() + float(sys.argv[1]); seed = int(sys.argv[2])
while time.time() < tend:
    seed += 1
    o = greedy_order(A.adj, seed, 0); A.submit(o, 'min-degree', {'seed': seed})
    r = run_w(A, Q, o, np.arange(1, 33), np.ones(32), 0., 1., .2, 3e6, seed, 0., 20, 'SA-global'); b = reroot(A, r[0], n, seed)
    A.submit(b, 'reroot-MCS', {'roots': n, 'seed': seed})
    r = run_w(A, Q, b, np.arange(1, 17), np.ones(16), 0., 3., .15, 1e8, seed, .03, 20, 'SA-all-widths', extra={'lineage': seed})
    own = r[1][:16].copy(); cur = {w: r[0] for w in range(1, 15)}
    print(seed, 'all-width run loss', int(own.sum()), flush=True)
    for w in range(1, 15):
        lev = [x for x in (w - 1, w, w + 1, w + 2) if x >= 1]; lam = [{-1: .1, 0: 1., 1: .3, 2: .1}[x - w] for x in lev]
        q = run_w(A, Q, cur[w], lev, lam, 0., 1.5, .12, 2e7, seed * 100 + w, .03, 20, 'SA-single-width', target=w,
                  tw=[1. if x == w else 0. for x in lev], extra={'lineage': seed})
        own = np.minimum(own, q[1][:16])
    t = A.load()[0][:16]
    print(seed, 'lineage loss', int(own.sum()), own.tolist(), 'equal to archive' if (own == t).all() else f'archive {t.tolist()}',
          'HV', select(A.load()[0], n)[0], flush=True)
