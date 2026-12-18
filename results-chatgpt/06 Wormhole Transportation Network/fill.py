"""Generate remaining routes, reserving nodes used by earlier routes."""

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from network import N, a, b, delays, dest, m, origins, v


def route(i, blocked, low, high, lam=0.68, clip=2.65):
    """Minimize a scalarized label at each (step, vertex), enforcing simplicity."""
    sign = 1 if delays[i] < low else -1
    w = v - lam * sign * m
    free = ~blocked[a] & ~blocked[b] & (a != dest)
    start = origins[i][~blocked[origins[i]]]
    if not len(start):
        return None
    if low + 4 < delays[i] < high - 4:
        # Even two maximal offsets in either direction are safe for the central ships.
        g = csr_matrix((v[free], (a[free], b[free])), shape=(N, N))
        ds, prev, _src = dijkstra(
            g, indices=start, min_only=True, return_predecessors=True
        )
        rev = [dest]
        while prev[rev[-1]] >= 0:
            rev.append(int(prev[rev[-1]]))
        if (
            np.isfinite(ds[dest])
            and len(rev) <= 501
            and (len(rev) - 1) * 2 < min(delays[i] - low, high - delays[i])
        ):
            return rev[::-1]
    core = free & ((w < clip) | ((b == dest) & (v < 20)) | np.isin(a, start))
    ids = np.flatnonzero(core)
    U, T, W = a[ids], b[ids], w[ids]
    # Each current label has a bit set of vertices already visited.
    bits = np.zeros((N, (N + 63) // 64), np.uint64)
    shift = np.left_shift(np.uint64(1), np.arange(N, dtype=np.uint64) % 64)
    word = np.arange(N) // 64
    bits[start, word[start]] |= shift[start]
    parent = np.zeros((501, N), dtype=np.int32)
    cost = np.full(N, 1e9)
    cost[start] = 0
    dt = np.zeros(N)
    var = dt.copy()
    incumbent = None
    best = 1e9
    for step in range(1, 501):
        val = cost[U] + W
        ok = (val < 1e6) & ((bits[U, word[T]] & shift[T]) == 0)
        c = np.full(N, 1e9)
        np.minimum.at(c, T[ok], val[ok])
        links = np.flatnonzero(ok & (val == c[T]))
        u, t = U[links], T[links]
        if len(links) == 0:
            break
        parent[step, t] = u
        bits[t] = bits[u]
        bits[t, word[t]] |= shift[t]
        dt[t] = dt[u] + m[ids[links]]
        var[t] = var[u] + v[ids[links]]
        cost = c
        if c[dest] < 1e6 and low <= delays[i] + dt[dest] <= high and var[dest] < best:
            best = var[dest]
            rev = [dest]
            for k in range(step, 0, -1):
                rev.append(int(parent[k, rev[-1]]))
            incumbent = rev[::-1]
        if best < 266 or (incumbent and step > len(incumbent) + 25):
            break
    return incumbent


def fill(pair, margin=3.0, reserve=None):
    """Compute feasible nonlimiting paths for given endpoints."""
    paths = {0: pair[0], 11: pair[1]}
    blocked = np.zeros(N, bool)
    if reserve is not None:
        blocked[reserve] = True
    lookup = csr_matrix((np.arange(len(a)), (a, b)), shape=(N, N))

    def info(i, path):
        ids = np.asarray(lookup[path[:-1], path[1:]]).ravel()
        assert (
            len(set(path)) == len(path)
            and np.all(a[ids] == path[:-1])
            and np.all(b[ids] == path[1:])
        )
        t = delays[i] + m[ids].sum()
        print(i, len(ids), round(t, 6), round(v[ids].sum(), 6), flush=True)
        blocked[path[:-1]] = True
        return t

    t0, t11 = [info(i, path) for i, path in paths.items()]
    low, high = t11 - 1000 + margin, t0 + 1000 - margin
    for i in [10, 1, 2, 9, 3, 4, 5, 6, 7, 8]:
        path = route(i, blocked, low, high)
        if path is None:
            raise ValueError(f"No path found for {i}")
        info(i, path)
        paths[i] = path
    return [paths[i][:-1] for i in range(12)]
