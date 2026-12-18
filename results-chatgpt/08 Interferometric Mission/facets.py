"""Facet test for single-satellite cell histories in the non-cropped regime."""
from itertools import combinations
import numpy as np


def facets(A, B, C, b):
    """Return a K x 9 matrix of unit rows, starting with the dependent rows.

    A, B, C, b are the arrays from problem.model(). A box of observed positions
    with center m and halfspan r intersects the dynamics iff
    abs(F @ m) <= abs(F) @ r for every returned row of F. Apply any desired
    cell-boundary margins when defining the box.
    """
    assert np.array_equal(np.sort(np.unique(b)), np.sort(b)) and max(b) < 9
    assert np.allclose(A @ B, C) and np.allclose(C[b], np.eye(6))
    # Every feasible position has all six basis coordinates within [-1,1].
    # Therefore each velocity is bounded by the 1-norm of its row of B.
    assert np.abs(B[3:]).sum(axis=1).max() < 10
    assert np.abs(C[9:]).sum(axis=1).max() < 1

    # L maps a displacement to the three residuals of the dynamics.
    dep = np.setdiff1d(np.arange(9), b)
    L = np.eye(9)[dep]
    L[:, b] = -C[dep]
    assert np.max(np.abs(L @ A[:9])) < 1e-10
    # The box is feasible iff the zonotope L@[-r,r] contains L@m.
    # In 3D each facet contains at least two independent generators.
    # The first three normals come from pairs of the identity columns.
    rows = [v / np.linalg.norm(v) for v in L]
    for g, h in combinations(L.T, 2):
        n = np.cross(g, h)
        if np.linalg.norm(n) < 1e-14:
            continue
        v = n @ L
        v /= np.linalg.norm(v)
        if all(min(np.linalg.norm(v-f), np.linalg.norm(v+f)) > 1e-11 for f in rows):
            rows.append(v)
    return np.ascontiguousarray(rows, dtype=np.float64)


def validate(A, B, C, b, size=21, margin=1e-5, n=500):
    """Compare single-satellite cell feasibility against independent LPs."""
    from scipy.optimize import linprog
    F = facets(A, B, C, b)
    rng = np.random.default_rng(55033)
    pred = rng.uniform(-0.88, 0.88, (n,6)) @ C[:9].T
    cells = (pred * size/2 + size//2).astype(int)
    # Include easy and near-feasible cases by perturbing one dependent cell.
    dep = np.setdiff1d(np.arange(9), b)
    cells[np.arange(n), rng.choice(dep, n)] += rng.integers(-2,3,n)
    cells = np.clip(cells, 0, size-1)
    lo = np.where(cells == 0, -1, (cells-size//2)*2/size) + margin
    hi = np.minimum(1, (cells+1-size//2)*2/size) - margin
    ok = np.all(np.abs((lo+hi) @ F.T) <= (hi-lo) @ np.abs(F.T) + 1e-12, axis=1)
    for lower, upper, expected in zip(lo,hi,ok):
        res = linprog(np.zeros(6), np.vstack((A,-A)),
                      np.r_[upper,np.ones(3),-lower,np.ones(3)],
                      bounds=(None, None), method='highs',
                      options={'primal_feasibility_tolerance':1e-9})
        assert res.status in (0, 2) and res.success == expected
    return dict(normals=len(F), passed=n, feasible=int(ok.sum()),
                velocity_limits=np.abs(B[3:]).sum(axis=1).tolist())


if __name__ == '__main__':
    from problem import model, official
    for name in ('dro','halo'):
        print(name, validate(*model(official(name))))
