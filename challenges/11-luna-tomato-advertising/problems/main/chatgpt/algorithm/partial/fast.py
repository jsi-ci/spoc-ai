"""Partial LP dives on a core of low reduced cost columns. Each prefix fixes one more column."""

from scipy.optimize._highspy._core import _Highs
import numpy as np
from scipy.sparse import hstack, vstack, eye
import time, sys
from patterns import matrix


def dive(y, r, rc, x, k, start, end, width=1300, steps=21):
    ids = np.argsort(rc)[:width]
    ids = ids[r[ids, 0] != 179]
    m = matrix(r[ids], len(y))[y > 0].astype(float)
    t = m.shape[0]
    B = vstack([np.ones(len(ids)), m])
    B = hstack([B, -eye(t + 1, t, k=-1)]).tocsc()
    g = np.r_[-r[ids, 1].astype(float), np.ones(t)]
    h = _Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("presolve", "off")
    h.addRows(t + 1, np.full(t + 1, -np.inf), np.r_[k, np.ones(t)], 0, [], [], [])
    h.addCols(
        len(g), g, np.zeros(len(g)), np.full(len(g), np.inf), B.nnz, B.indptr, B.indices, B.data
    )
    h.run()
    basis = h.getBasis()
    print("initial", h.getObjectiveValue() + t, h.getRunTime(), flush=True)
    for seed in range(start, end):
        rng = np.random.default_rng(seed)
        h.setBasis(basis)
        fixed = []
        tt = time.time()
        for d in range(steps + 1):
            h.run()
            lb = h.getObjectiveValue() + t
            if d == steps:
                break
            w = np.asarray(h.getSolution().col_value)[: len(ids)]
            w[fixed] = 0
            active = np.where(w > 1e-4)[0]
            mass = w[active]
            sim = (m[:, active].T @ m[:, active]).toarray()
            sim /= np.maximum(np.diag(sim), 1)
            support = np.maximum((sim - 0.68) / 0.32, 0) @ mass
            priority = (mass**0.77) * (support**0.23)
            if seed:
                priority *= np.exp(rng.normal(0, 0.27, len(priority)))
            choose = priority.argmax()
            pos = active[choose]
            fixed.append(pos)
            h.changeColBounds(pos, 1, 1)
        for pos in fixed:
            h.changeColBounds(pos, 0, np.inf)
        ix = ids[fixed]
        print(seed, round(lb, 3), round(time.time() - tt, 2), ix.tolist(), flush=True)
        np.savetxt("seed%d-%d.txt" % (k, seed), ix, fmt="%d")


if __name__ == "__main__":
    y = np.load("../constants.npz")["y"]
    r = np.load("../cols.npz")["r"]
    k = int(sys.argv[1])
    lp = np.load("../lp%d.npz" % k)
    dive(y, r, lp["rc"], lp["x"], k, *map(int, sys.argv[2:]))
