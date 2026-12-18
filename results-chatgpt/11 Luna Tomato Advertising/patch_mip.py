"""MILP allowing joint orbit substitution, integer shifts and half ramps."""

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp
from pathlib import Path
from patterns import matrix
from soft import ramps
import time, sys


def half_model(S, y, orbits, k, prior, seconds):
    # S is measured in half units. The clipped square loss is represented
    # at the attainable integer levels. Auxiliary off switches represent saturation.
    rows = np.flatnonzero(S.getnnz(axis=1))
    S = S[rows].astype(float)
    y = y[rows]
    off = np.flatnonzero(y == 0)
    m, n = S.shape
    t = len(off)
    groups = sparse.csr_matrix((np.ones(n), (orbits, np.arange(n))), shape=(779, n))
    groups = groups[groups.sum(1).A1 > 5]
    G = sparse.vstack([np.ones(n), groups])
    mat = [sparse.hstack([G, sparse.csr_matrix((G.shape[0], m + t))])]
    lo = [k] + [-np.inf] * groups.shape[0]
    hi = [k] + [5.0] * groups.shape[0]
    for a, b in [(-3.0, 4.0), (-1.0, 2.0)]:
        mult = np.where(y == 0, -a, a)
        c = np.where(y == 0, 2 - b, b)
        big = np.maximum(0, (S.sum(1).A1 * mult + c)[off] - 4)
        switch = sparse.csr_matrix((-big, (off, np.arange(t))), shape=(m, t))
        mat.append(sparse.hstack([S.multiply(mult[:, None]), -sparse.eye(m), switch]))
        lo.extend([-np.inf] * m)
        hi.extend(-c)
    neg = sparse.csr_matrix((-np.ones(t), (np.arange(t), off)), shape=(t, m))
    mat.append(sparse.hstack([sparse.csr_matrix((t, n)), neg, 4 * sparse.eye(t)]))
    lo.extend([-np.inf] * t)
    hi.extend([0] * t)
    res = milp(
        c=np.r_[prior, np.ones(m), np.zeros(t)],
        integrality=np.r_[np.ones(n), np.zeros(m), np.ones(t)],
        bounds=Bounds(0, np.r_[np.ones(n), np.full(m, 4), np.ones(t)]),
        constraints=LinearConstraint(sparse.vstack(mat, format="csc"), lo, hi),
        options={"mip_rel_gap": 0.0, "time_limit": seconds},
    )
    if res.x is None:
        return None, None
    return np.flatnonzero(res.x[:n] > 0.5), res.fun / 4


def patches(k, seed, rounds, out, parents):
    z = dict(np.load("constants.npz"))
    y = z["y"]
    db = np.load("cols.npz")
    r, p = db["r"], db["p"]
    c = np.load("lp%d.npz" % k)["rc"]
    rng = np.random.default_rng(seed)
    hit = np.flatnonzero(c < 8)
    M = matrix(r[hit], len(y)).T.astype(np.float32).tocsr()
    code = np.full(len(r), -1, int)
    code[hit] = np.arange(len(hit))
    bank = [
        np.array(list(map(int, Path(f).read_text().splitlines()[int(n)].split()[5:]))) % len(r)
        for f, n in parents
    ]
    tic = time.perf_counter()
    with open(out, "x") as stream:
        for i in range(rounds):
            x = bank[i % len(bank)] if rng.random() < 0.30 else bank[0]
            cov = M[code[x]].T.toarray()
            damage = M @ (cov * (2 * y[:, None] - 1))
            R = damage.max(1)
            dist = damage.sum(1) - R
            # Keep neighbors of each parent column and plausible replacements
            # for multiple conflicting columns, then solve the smaller problem.
            w = rng.uniform(0.0, 1.4)
            pref = (
                r[hit, 1]
                - R * 0.35 * rng.uniform(-0.45, 0.45)
                - dist * rng.uniform(0.36, 1.22)
                - w * c[hit]
            )
            pref += rng.normal(0, 1.6, len(hit))
            keep = np.unique(
                np.r_[
                    code[x],
                    np.argsort(-pref)[: rng.integers(90, 255)],
                    np.argpartition(-damage, 3, axis=0)[:3].ravel(),
                ]
            )
            choice = hit[keep]
            a, S = ramps(r[choice], p[choice], **z)
            ids = (choice[None, :] + np.arange(3)[:, None] * len(r)).ravel()
            penalty = rng.uniform(0, 0.15) * np.tile(c[choice], 3)
            sel, v = half_model(S, y, r[ids % len(r), 0], k, penalty, 3.0)
            if sel is None:
                continue
            idx = ids[sel]
            print(i, seed, w, 0, v, *idx, file=stream, flush=True)
            bank.append(idx % len(r))
            print(i, round(time.perf_counter() - tic, 2), round(v, 4), len(keep), flush=True)


if __name__ == "__main__":
    patches(*map(int, sys.argv[1:4]), sys.argv[4], [a.split(":") for a in sys.argv[5:]])
