"""Exact cardinality-constrained hypervolume selection for two objectives."""

from collections import deque
from operator import index

import numpy as np


def select(points, k=100, ref=(2500.0, 4000.0)):
    """Return original row indices maximizing dominated area, in increasing ΔV.

    Pass feasible [ΔV, days] rows. Nonfinite coordinates, rows with zero or
    negative reference width/height, duplicates and dominated points are
    discarded. Tied duplicates retain their first index. Both objectives are
    minimized. With N input rows and F retained points, this takes
    O(N log N + k F) time. Selection returns at most k distinct indices.
    """
    k = index(k)
    if k <= 0:
        return []
    p = np.asarray(points, dtype=float)
    if p.size == 0:
        return []
    if p.ndim != 2 or p.shape[1] != 2:
        raise ValueError("expected an N by 2 array of objective values")
    rx, ry = ref
    idx = np.flatnonzero(np.isfinite(p).all(axis=1) & (p < (rx, ry)).all(axis=1))
    if not idx.size:
        return []
    idx = idx[np.lexsort((p[idx, 1], p[idx, 0]))]
    y = p[idx, 1]
    idx = idx[np.r_[True, y[1:] < np.minimum.accumulate(y[:-1])]]
    n = len(idx)
    if n <= k:
        return idx.tolist()

    # Rectangle widths strictly decrease, heights strictly increase. For a
    # t-point chain ending at i with predecessor j, the increase in area is
    # w[i] * (h[i] - h[j]). D[j] stores the best (t-1)-point area ending at j.
    # Each predecessor therefore defines a line D[j] + h[j] * x evaluated at
    # x = -w[i]. Slopes and queries both increase, allowing a monotone deque.
    w = (rx - p[idx, 0]).tolist()
    h = (ry - p[idx, 1]).tolist()
    # Leave room to complete the chain. For length t, only the end indices
    # t-1 through n-k+t-1 can appear in the final answer.
    span = n - k + 1
    parent = np.empty((k - 1, span), dtype=np.int32)
    prev = [w[i] * h[i] for i in range(span)] + [0.0] * (k - 1)
    for start in range(1, k):
        curr = [0.0] * n
        hull = deque()
        row = parent[start - 1]
        for i in range(start, start + span):
            c = i - 1
            while len(hull) >= 2:
                a, b = hull[-2], hull[-1]
                # Remove b if the intersection of (a, b) is at or after
                # that of (b, c), leaving no interval where b is best.
                if (prev[a] - prev[b]) * (h[c] - h[b]) < (prev[b] - prev[c]) * (
                    h[b] - h[a]
                ):
                    break
                hull.pop()
            hull.append(c)
            while len(hull) >= 2:
                a, b = hull[0], hull[1]
                if prev[b] - prev[a] < w[i] * (h[b] - h[a]):
                    break
                hull.popleft()
            j = hull[0]
            row[i - start] = j
            curr[i] = prev[j] + w[i] * (h[i] - h[j])
        prev = curr

    i = max(range(k - 1, n), key=prev.__getitem__)
    chain = [i]
    for start in range(k - 1, 0, -1):
        i = int(parent[start - 1, i - start])
        chain.append(i)
    return idx[chain[::-1]].tolist()
