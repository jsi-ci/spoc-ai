"""Exact 2D hypervolume subset selection for feasible ESA objective pairs."""

from collections import deque

import numpy as np


def _front(points):
    """Return original row indices, increasing widths and decreasing heights."""
    p = np.asarray(points, dtype=float).reshape(-1, 2)
    idx = np.flatnonzero(np.isfinite(p).all(axis=1) & (p < (1.2, 1.4)).all(axis=1))
    idx = idx[np.lexsort((p[idx, 0], p[idx, 1]))]
    f = p[idx, 0]
    idx = idx[f < np.minimum.accumulate(np.r_[np.inf, f])[:-1]]
    return idx, 1.2 - p[idx, 0], 1.4 - p[idx, 1]


def score(points):
    """Signed ESA score for any number of feasible objective pairs (lower wins)."""
    _, w, h = _front(points)
    return -10000.0 * float(np.dot(np.diff(w, prepend=0.0), h))


def select(points, k=100):
    """Return up to k original indices in ascending f2 order. Filter constraints first.

    After Pareto pruning, appending i after j adds (w[i] - w[j]) * h[i].
    Each dynamic programming layer therefore queries the upper envelope of
    lines with slope w[j] and intercept previous[j] at -h[i]. Both slopes
    and query locations increase, so each line enters and leaves at most
    once per layer. Time is O(n log n + k m) for m Pareto points.
    """
    idx, widths, heights = _front(points)
    if k <= 0:
        return idx[:0]
    if k >= len(idx):
        return idx
    w, h = widths.tolist(), heights.tolist()
    # Row t stores exactly t+1 selected points, ending at indices t ... t+size-1.
    # Reserve enough points for subsequent rows.
    size = len(idx) - k + 1
    parents = np.empty((k, size), dtype=np.int32)
    prev = (widths[:size] * heights[:size]).tolist()
    for t in range(1, k):
        hull = deque()
        cur = []
        for j, b in enumerate(prev):
            i = t + j
            x, y = w[i - 1], h[i]
            # Discard the middle line if it has no interval of optimality.
            while len(hull) >= 2:
                x0, b0, _ = hull[-2]
                x1, b1, _ = hull[-1]
                if (b1 - b0) * (x - x1) > (b - b1) * (x1 - x0):
                    break
                hull.pop()
            hull.append((x, b, j))
            while len(hull) >= 2:
                x0, b0, _ = hull[0]
                x1, b1, _ = hull[1]
                if b1 - b0 < y * (x1 - x0):
                    break
                hull.popleft()
            x0, b0, parents[t, j] = hull[0]
            cur.append(b0 + (w[i] - x0) * y)
        prev = cur

    j = int(np.argmax(prev))
    result = np.empty(k, dtype=np.intp)
    for t in reversed(range(k)):
        result[t] = idx[t + j]
        if t:
            j = parents[t, j]
    return result
