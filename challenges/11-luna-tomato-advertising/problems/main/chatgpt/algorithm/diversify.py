"""Generate diverse LP-guided packing neighborhoods around fixed partial choices."""

import numpy as np
from search import Pack
import time, sys
from patterns import matrix
from pricing import price
from scipy.optimize import linprog
from scipy.sparse import hstack, vstack, eye


def residual(y, r, k, rc, fixed):
    mask = matrix(r[fixed], len(y)).sum(1).A1 == 0
    idx = np.flatnonzero(rc < 7.5)
    M = matrix(r[idx], len(y))
    g = M.T @ ((2.0 * y - 1) * mask)
    t = (mask & (y == 1)).sum()
    M = M[mask & (y == 1)].astype(float)
    cols = np.argsort(rc[idx] + r[idx, 1] - g)[:2000]
    for i in range(6):
        B = hstack([vstack([np.ones(len(cols)), M[:, cols]]), -eye(t + 1, t, k=-1)])
        sol = linprog(
            np.r_[-g[cols], np.ones(t)],
            A_ub=B,
            b_ub=np.r_[k - len(fixed), np.ones(t)],
            bounds=(0, None),
            method="highs-ds",
        )
        dual = -sol.ineqlin.marginals
        cost = dual[0] + M.T @ dual[1:] - g
        if cost.min() > -0.03:
            break
        cols = np.union1d(cols[sol.x[: len(cols)] > 1e-8], np.argsort(cost)[:1700])
    c = np.full(len(r), 30.0)
    c[idx] = cost
    c[fixed] = 0
    return c


def diverse(k, seed, out, cycles, steps, initial):
    y = np.load("constants.npz")["y"]
    r = np.load("cols.npz")["r"]
    c = np.load("lp%d.npz" % k)["rc"]
    rng = np.random.default_rng(seed)
    t = time.perf_counter()
    if initial:
        cc = residual(y, r, k, c, np.array(initial))
        c = 0.15 * c + 0.85 * cc
    print("pricing done", round(time.perf_counter() - t, 2), flush=True)
    opt = None
    best = -1
    with open(out, "x") as stream:
        for i in range(cycles):
            if i % 7 == 0:
                keep = int(rng.uniform(550, 2500))
                priority = c + rng.exponential(0.22, len(c))
                idx = np.argsort(priority)[:keep]
                extras = initial if opt is None else list(opt) + initial
                ix = np.union1d(idx, np.array(extras, int))
                a = Pack(r, y, c, len(ix), ix)
            b = float(rng.uniform(0.09, 0.88))
            temp = float(rng.uniform(1.05, 3.8))
            run_seed = int(rng.integers(1 << 30))
            x = initial
            if opt is not None and rng.random() < 0.57:
                x = rng.permutation(opt)[: int(rng.integers(k // 2, k + 1))]
                temp *= 0.66
            v, ind = a.run(run_seed, k, steps, b, temp, x)
            quality = v + (b - 0.08) * sum(c[ind])
            if quality > best:
                best = quality
                opt = ind
            print(i, run_seed, b, temp, v, *ind, file=stream, flush=True)
            print(
                i, round(time.perf_counter() - t, 2), round(quality, 2), round(best, 2), flush=True
            )


if __name__ == "__main__":
    k, seed, cycles, steps = map(int, sys.argv[1:5])
    diverse(k, seed, sys.argv[5], cycles, steps, list(map(int, sys.argv[6:])))
