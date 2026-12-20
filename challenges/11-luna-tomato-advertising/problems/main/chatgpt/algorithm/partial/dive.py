"""Partial LP diving with residual column generation for fixed-size fleets."""

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import hstack, vstack, eye
import time, sys
from patterns import matrix


def dive(y, r, rc, x, k, seed, steps=17, width=2000):
    rng = np.random.default_rng(seed)
    ids = np.flatnonzero((rc < 4.2) & (r[:, 0] != 179))
    A = matrix(r[ids], len(y)).tocsc()
    covered = np.zeros(len(y), bool)
    idx = np.argsort(rc[ids])[:width]
    base = np.asarray(x[ids]).copy()
    fixed = []
    t0 = time.time()
    path = []
    for step in range(steps + 1):
        m = A[(y > 0) & (~covered)].astype(float)
        t = m.shape[0]
        loss = A.T @ ((y == 0) & (~covered)).astype(float)
        gain = np.asarray(m.sum(axis=0)).ravel() - loss
        cap = k - len(fixed)
        neg = covered @ (1.0 - y)
        for it in range(5):
            B = vstack([np.ones(len(idx)), m[:, idx]])
            B = hstack([B, -eye(t + 1, t, k=-1)])
            sol = linprog(
                np.r_[-gain[idx], np.ones(t)],
                A_ub=B,
                b_ub=np.r_[cap, np.ones(t)],
                bounds=(0, None),
                method="highs-ds",
            )
            if not sol.success:
                raise RuntimeError(sol.message)
            w = sol.x[: len(idx)]
            dual = -sol.ineqlin.marginals
            costs = dual[0] + m.T @ dual[1:] - gain
            active = idx[w > 1e-5]
            mass = w[w > 1e-5]
            idx = np.union1d(active, np.argsort(costs)[: width if step < 8 else width // 2])
            if costs.min() > -0.3:
                break
        lb = neg + t + sol.fun
        if step == steps:
            break
        # Sum nearby LP mass in each basin. Prefer columns with a high fraction of LP support and robust alignment.
        sim = (m[:, active].T @ m[:, active]).toarray()
        sim = sim / np.maximum(np.diag(sim), 1)
        support = np.maximum((sim - 0.68) / 0.32, 0) @ mass
        priority = (mass**0.70) * (support**0.30)
        if seed:
            priority *= np.exp(rng.normal(0, 0.27, len(priority)))
        choose = priority.argmax()
        pos = active[choose]
        j = ids[pos]
        path.append(
            [
                round(float(lb), 4),
                int(j),
                round(float(mass[choose]), 3),
                round(float(support[choose]), 3),
            ]
        )
        fixed.append(int(j))
        covered[A.indices[A.indptr[pos] : A.indptr[pos + 1]]] = True
        print(
            seed,
            step + 1,
            round(time.time() - t0, 2),
            it + 1,
            round(lb, 2),
            round(costs.min(), 2),
            j,
            round(mass[choose], 2),
            r[j, : 3 + r[j, 2]],
            flush=True,
        )
    print(seed, round(lb, 3), fixed, flush=True)
    return path, lb


if __name__ == "__main__":
    y = np.load("../constants.npz")["y"]
    r = np.load("../cols.npz")["r"]
    k = int(sys.argv[1])
    lp = np.load("../lp%d.npz" % k)
    for s in map(int, sys.argv[2:]):
        p, l = dive(y, r, lp["rc"], lp["x"], k, s, steps=21, width=1700)
        np.savetxt("seed%d-%d.txt" % (k, s), [e[1] for e in p], fmt="%d")
