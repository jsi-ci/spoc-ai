"""Price binary patterns against an LP relaxation of partial coverage."""

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import hstack, vstack, eye
from patterns import matrix


def price(Y, R, k, verbose=True):
    A = matrix(R, len(Y))
    gain = R[:, 1].astype(float)
    assert np.array_equal(A.T @ (2.0 * Y - 1), gain)
    M = A[Y.astype(bool)].astype(np.float64)
    t = M.shape[0]
    idx = np.where(gain > 40)[0]
    for i in range(22):
        B = vstack([np.ones(len(idx)), M[:, idx]])
        B = hstack([B, -eye(t + 1, t, k=-1)])
        sol = linprog(
            np.r_[-gain[idx], np.ones(t)],
            A_ub=B,
            b_ub=np.r_[k, np.ones(t)],
            bounds=(0, None),
            method="highs-ds",
        )
        assert sol.success
        dual = -sol.ineqlin.marginals
        costs = dual[0] + M.T @ dual[1:] - gain
        if verbose:
            print(k, i, t + sol.fun, costs.min(), np.count_nonzero(costs < 0.01), flush=True)
        if costs.min() > -1e-6 or i == 21:
            break
        idx = np.union1d(idx[sol.x[: len(idx)] > 1e-8], np.argsort(costs)[:4200])
    x = np.zeros(len(R))
    x[idx] = sol.x[: len(idx)]
    return dict(rc=costs, x=x, dual=dual)


if __name__ == "__main__":
    y = np.load("constants.npz")["y"]
    r = np.load("cols.npz")["r"]
    import sys

    for k in map(int, sys.argv[1:]):
        z = price(y, r, k)
        np.savez_compressed("lp%d.npz" % k, **z)
        for j in np.flatnonzero(z["x"] > 0.09):
            print(j, round(z["x"][j], 3), r[j, : 3 + r[j, 2]])
