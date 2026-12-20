"""Branch on a fractional arc and reuse the LP basis between children."""

from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from network import N, dest, goal
from pathlp import INF, Model, stamp


def narrow(th, base):
    groups = []
    for i in [0, 1]:
        with np.load(Path(base) / f"strongfilter_{i}.npz") as data:
            groups.append(data["l"][data["price"] < th])
    return groups


def extract(p, x):
    paths = []
    stats = []
    for i in [0, 1]:
        idx = np.where((p.U // N == i) & (x > 0.5))[0]
        if len(idx) > 501:
            return
        edges = {int(p.U[j]) % N: int(p.T[j]) % N for j in idx}
        u = dest
        path = []
        while u in edges:
            u = edges.pop(u)
            path.append(u)
        if edges or not path or path[-1] != dest:
            return
        paths.append(path)
        stats.append([float(p.M[idx].sum()), float(p.V[idx].sum())])
    cost = max(row[1] for row in stats)
    gain = sum(row[0] for row in stats)
    if gain < goal + 0.0001:
        return
    return cost, gain, paths


def branch(groups, seed, nodes, limit=273.8):
    """Return successive improvements of the two-route subproblem."""
    p = Model(groups)
    candidates = []
    h = p.h
    x = p.relax(False, 50)
    if x is None:
        return candidates
    print("root", stamp(), len(x), len(p.known), p.h.getObjectiveValue(), flush=True)
    rng = np.random.default_rng(seed)
    stats = [0]
    h.setOptionValue("presolve", "off")
    best = limit

    def dfs(depth):
        nonlocal best
        if stats[0] >= nodes:
            return
        while True:
            stats[0] += 1
            x = p.solve()
            if x is None:
                return
            score = h.getObjectiveValue()
            if stats[0] % 200 == 0:
                print(stamp(), stats, depth, len(p.known), score, best, flush=True)
            if score >= best - 1.0e-7:
                return
            frac = (x > 1e-6) & (x < 1 - 1e-6)
            f = p.ids[frac]
            if not len(f):
                ans = extract(p, x)
                if ans:
                    best = score
                    candidates.append((stats[0], ans[2]))
                    print("solution", stamp(), stats, depth, ans[:2], flush=True)
                    return
            # Cheap disconnected-component separation for both integer and fractional flows.
            nc = 0
            active = x > 1e-6
            idx = p.ids[active]
            U, T = p.U[idx], p.T[idx]
            g = csr_matrix((np.ones(len(U)), (U, T)), shape=(2 * N, 2 * N))
            _, comps = connected_components(g, directed=False)
            detached = comps[U] != comps[dest + (U // N) * N]
            if detached.any():
                cuts = []
                for cid in np.unique(comps[U[detached]]):
                    sub = idx[comps[U] == cid]
                    group = frozenset(p.U[sub])
                    if len(group) <= 2:
                        continue
                    k = p.U[sub[x[sub].argmax()]]
                    cuts.append((k, group))
                nc = p.cuts(cuts)
            if nc:
                continue
            if len(f) == 0:
                return
            break
        # Branch where both alternatives affect many arcs of the support graph.
        y = np.round(np.minimum(x[f], 1 - x[f]), 6)
        _un, ids, cnt = np.unique(y, return_inverse=True, return_counts=True)
        priority = np.power(cnt[ids], 0.4) * y**0.65 * rng.uniform(0.85, 1.15, len(y))
        j = f[priority.argmax()]
        hi = int(x[j] > 0.5)
        for val in [hi, 1 - hi]:
            h.changeColBounds(j, val, val)
            dfs(depth + 1)
        h.changeColBounds(j, 0, INF)

    dfs(0)
    print("end", stamp(), stats, best, "unresolved LPs", p.unresolved, flush=True)
    return candidates
