"""Price and solve small mixed-integer neighborhoods near a packing."""

import numpy as np
from pathlib import Path
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import hstack, vstack, eye, csr_matrix
from patterns import matrix
import time, sys


def optimize(r, y, ix, A, mg, fixed, k, seconds):
    # Fixed pulses remove samples from the residual problem. Uncovered positives,
    # clipped on overlap, are represented with continuous penalty variables.
    ext = np.bincount(r[fixed, 0], minlength=779)
    m = len(ix)
    groups = csr_matrix((np.ones(m), (r[ix, 0], np.arange(m))), shape=(779, m))
    constraint = np.flatnonzero(groups.sum(1).A1 + ext > 5)
    F = vstack([np.ones(m), groups[constraint], A[:, ix]]).tocsc()
    t = A.shape[0]
    F = hstack([F, -eye(F.shape[0], t, k=-1 - len(constraint))]).tocsc()
    ub = np.r_[k - len(fixed), 5 - ext[constraint], np.ones(t)]
    lb = np.full(len(ub), -np.inf)
    lb[0] = ub[0]
    res = milp(
        c=np.r_[-mg[ix], np.ones(t)],
        integrality=np.r_[np.ones(m), np.zeros(t)],
        bounds=Bounds(0, np.r_[np.ones(m), np.full(t, np.inf)]),
        constraints=LinearConstraint(F, lb, ub),
        options=dict(time_limit=seconds, mip_rel_gap=0.0),
    )
    if res.x is None:
        return None, None
    return np.r_[fixed, ix[res.x[:m] > 0.5]], -res.fun


def lns(k, seed, nrep, fname, initial, wide=False):
    y = np.load("constants.npz")["y"]
    r = np.load("cols.npz")["r"]
    c = np.load("lp%d.npz" % k)["rc"]
    rng = np.random.default_rng(seed)
    hit = np.flatnonzero(c < 6.5)
    M = matrix(r[hit], len(y)).astype(float)
    ref = np.full(len(r), -1, int)
    ref[hit] = np.arange(len(hit))
    support = [
        np.array(list(map(int, Path(f).read_text().splitlines()[int(n)].split()[5:]))) % len(r)
        for f, n in initial
    ]
    support = [ref[idx] for idx in support if min(ref[idx]) >= 0]
    tic = time.perf_counter()
    best = -1
    promising = None
    with open(fname, "x") as out:
        for i in range(nrep):
            curr = (
                promising
                if promising is not None and rng.random() < 0.54
                else support[rng.integers(len(support))]
            )
            L = M[:, curr]

            q = int(rng.integers(14, 22) if wide else rng.integers(7, 15))
            # Assign a random center, release intersecting or related pulses.
            h = rng.integers(k)
            overlap = (M.T @ L).toarray()
            similarity = (overlap.T @ overlap[:, h]).ravel()
            priority = rng.random(k) + rng.uniform(0, 4) * similarity / similarity.max()
            lock = curr[np.argsort(priority)[:-q]]
            fixed = M[:, lock].sum(1).A1 > 0
            A = M[(~fixed) & (y == 1)]
            mg = M.T @ ((2.0 * y - 1) * (~fixed))
            adj = overlap[:, np.argsort(priority)[-q:]]
            R = adj.max(1)
            damage = adj.sum(1) - R
            # Favor either direct substitutes or compatible pieces from elsewhere.
            bias = float(rng.uniform(0.012, 0.19))
            pref = (
                mg
                - c[hit] * rng.uniform(0.1, 2.1)
                - rng.uniform(0.15, 0.55) * damage
                + rng.uniform(0.03, 0.28) * R
            )
            pref += rng.normal(0, 0.55 if wide else 1.15, len(pref))
            ix = np.union1d(
                np.argsort(-pref)[
                    : int(rng.integers(310, 801) if wide else rng.integers(140, 391))
                ],
                np.setdiff1d(curr, lock),
            )
            idx, s = optimize(r[hit], y, ix, A, mg - bias * c[hit], lock, k, 1.5 if wide else 1.8)
            if idx is None:
                continue
            val = s + np.sum((2.0 * y - 1) * fixed) - bias * sum(c[hit[lock]])
            quality = val + (bias - 0.045) * sum(c[hit[idx]])
            if quality > best:
                best = quality
                promising = idx
            if len(set(curr).difference(idx)) > 0:
                support.append(idx)
            print(i, seed, bias, 0, val, *hit[idx], file=out, flush=True)
            print(
                i,
                round(time.perf_counter() - tic, 2),
                round(quality, 2),
                round(best, 2),
                len(support),
                flush=True,
            )


if __name__ == "__main__":
    lns(*map(int, sys.argv[1:4]), sys.argv[4], [a.split(":") for a in sys.argv[5:]])
