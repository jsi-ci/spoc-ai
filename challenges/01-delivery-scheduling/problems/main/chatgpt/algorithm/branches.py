"""Branch on station handovers, keeping all asteroid assignments fractional."""

import bisect
from finish import _load, _problem, highspy
from refine import top
import time


def explore(row, flex, floor, save, budget=30, limit=400):
    order = list(row[:12])
    init = row[12:]
    start = time.monotonic()
    h, ts = _problem(order, list(init), flex)
    tdict = {r[:3]: r[3] for r in _load()[0]}
    n = len(ts)
    by = [[] for _ in range(13)]
    for i, t in enumerate(ts):
        by[t[1]].append((tdict[t], i))
    # Retain only undominated cuts. Two cuts retaining the same options on
    # one side need only the choice with more options on the opposite side.
    choices = []
    flags = []
    col = n + 1
    for j, (a, b) in enumerate(zip(order, order[1:])):
        lo = init[j] - flex
        hi = init[j] + flex
        left = sorted(set(t for t, i in by[a]))
        right = sorted(set(t - 1000 for t, i in by[b]))
        thresholds = {t: col + k for k, t in enumerate(t for t in left if t > right[0])}
        col += len(thresholds)
        opts = {}
        for t in [lo] + [t for t in left if lo < t <= hi]:
            opts[bisect.bisect_left(right, t)] = t
        cuts = list(opts.values())
        choices.append(cuts)
        flags.append([None] + [thresholds[t] for t in cuts[1:]])
    assert col == h.getNumCol()
    starts = [0] * 11
    stops = [len(v) - 1 for v in choices]
    unique = {}
    nodes = 0
    peak = 0.0
    h.setOptionValue("solver", "simplex")

    def dfs():
        nonlocal nodes, peak
        if time.monotonic() - start > budget or len(unique) >= limit:
            return
        nodes += 1
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            return
        val = h.getObjectiveValue()
        if val < floor:
            return
        y = h.getSolution().col_value
        # Branch on the flag nearest 1/2. If all flags are integral, split
        # around active cuts to enumerate alternate high-valued matrices.
        branch = (-1.0, -1, -1)
        for j in range(11):
            a, b = starts[j], stops[j]
            if a == b:
                continue
            for k in range(a + 1, b + 1):
                frac = min(y[flags[j][k]], 1 - y[flags[j][k]])
                metric = frac + 1e-6 * (b - a - abs(2 * k - a - b - 1))
                if metric > branch[0]:
                    branch = metric, j, k
        score, j, k = branch
        if j < 0:
            tt = tuple(choices[j][k] for j, k in enumerate(starts))
            key = round(val, 10)
            if key not in unique:
                unique[key] = tt
                save(tuple(order) + tt, val)
                peak = max(peak, val)
            return
        var = flags[j][k]
        l, r = starts[j], stops[j]
        first = int(y[var] > 0.5)
        for side in [first, 1 - first]:
            if side:
                starts[j] = k
            else:
                stops[j] = k - 1
            h.changeColBounds(var, side, side)
            dfs()
            h.changeColBounds(var, 0.0, 1.0)
            starts[j], stops[j] = l, r

    dfs()
    print(
        order, round(time.monotonic() - start, 2), nodes, len(unique), peak, flush=True
    )


if __name__ == "__main__":
    import sys

    out, flex, floor, secs, offset, count, *files = sys.argv[1:]
    with open(out, "w", buffering=1) as f:

        def save(row, val):
            print(*row, val, file=f)

        for r, v in top(files, int(count) + int(offset))[int(offset) :]:
            explore(r, int(flex), float(floor), save, float(secs))
