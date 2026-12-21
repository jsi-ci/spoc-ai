import numpy as np
from torso_core import *


def order_of(par, d):
    return order_from_parent(par.astype(np.int64), d.astype(np.int64), -1)[0]


def run_sa(A, order, lev, lam, kt, T0, T1, iters, seed, pj, jmax, method, target, extra=None):
    lev = np.asarray(lev, np.int32)
    lam = np.asarray(lam, np.float64)
    r = sa(A.adj, np.asarray(order, np.int64), lev, lam, kt, float(T0), float(T1), int(iters), int(seed), 500,
           float(pj), int(jmax))
    od = order_of(r[0], r[1])
    P = dict(levels=[int(x) for x in lev], weights=[round(float(x), 4) for x in lam], T0=round(float(T0), 4),
             T1=round(float(T1), 5), iters=int(iters), seed=int(seed), pjump=pj, jmax=int(jmax))
    if extra:
        P.update(extra)
    prof, hv, ws, ni = A.submit(od, method, P, moves=int(r[6]), target=target)
    return od, prof, hv, ws, ni, r


def reroot(A, order, tries, seed, score=None):
    """Best re-rooting of the chordal completion of `order` (maximum cardinality search)."""
    rs = np.random.default_rng(seed)
    g = filled_graph(A.adj, np.asarray(order, np.int64))
    c = np.arange(A.n) if tries >= A.n else rs.choice(A.n, tries, replace=False)
    best = None
    for v in c:
        q = mcs_order(g, int(v), seed)
        t = profile_of_order(A.adj, q, A.W)[0]
        s = t.sum() if score is None else score(t)
        if best is None or s < best[0]:
            best = (s, q)
    return best[1]
