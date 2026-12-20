"""Price low vertices that can be removed along with the 400-clique prefix."""

import igraph as ig
from large_solver import split, low_order
from engine import graph
from large_joint import prefix, exposure, peel, suffix


def families(first=False, forbid=frozenset()):
    a, b, c, low = split()
    g = graph("large")
    if first:
        a, b = b, a
    n = len(g)
    src, sink = n * 2, n * 2 + 1
    left = sorted((b | low) - forbid)
    right = sorted(a | c | low)
    arcs = [(src, i) for i in left] + [(i + n, sink) for i in right]
    impl = [(i, j + n) for i in left for j in sorted((g[i] | {i}) - b)]
    rel = ig.Graph(2 * n + 2, arcs + impl, directed=True)
    found = set()
    for price in [
        1,
        5,
        10,
        15,
        20,
        25,
        30,
        35,
        40,
        50,
        60,
        80,
        100,
        120,
        150,
        180,
        210,
        250,
    ]:
        caps = [1000 - price] * len(left) + [1000] * len(right) + [10**8] * len(impl)
        y = frozenset(rel.st_mincut(src, sink, caps).partition[0]) & set(left)
        if y in found:
            continue
        found.add(y)
        border = set().union(*(g[i] for i in y)) - y
        if not (y & b) or len(border) > 400:
            continue
        yield y, border


def candidates():
    a, b, c, low = split()
    g = graph("large")
    core = sorted(i for i in c if len(g[i]) == 499)
    standard_low = low_order()[0]
    for y, border in families():
        table = exposure(300, frozenset(y | border & a))
        # Prefix of clique A may not contain any contact of the other component.
        for k in range(max(124, len(border) - 1), 139):
            x = prefix(table, 300, k)
            if x is None or x & border:
                continue
            private = core[: 499 - k]
            early = private + sorted(y & low) + sorted(y & b) + sorted(x)
            _, adj = suffix(x, y)
            delay = (low & adj.keys()) - border
            later = [i for i in standard_low if i not in adj and i not in y]
            later.extend(peel(adj, k, delay))
            yield (
                f"bridge_{len(y)}_{k}",
                early + later + sorted(c - set(private)),
                len(early),
            )


def trim(side, group, k):
    """Peel back a closed cut one vertex at a time for a prescribed budget."""
    g = graph("large")
    side = set(side)
    counts = {}
    for i in side:
        for j in g[i] - side - group:
            counts[j] = counts.get(j, 0) + 1
    while True:
        best = max(
            side,
            key=lambda i: (
                sum(counts.get(j) == 1 for j in g[i] - group),
                i not in group,
                len(g[i] - group),
                i,
            ),
        )
        extra = (
            len(group - side)
            + len(counts)
            + 1
            - sum(counts.get(j) == 1 for j in g[best] - group)
        )
        if extra > k:
            break
        side.remove(best)
        for j in g[best] - side - group:
            counts[j] -= 1
            if counts[j] == 0:
                del counts[j]
        if best not in group:
            count = len(g[best] & side)
            if count:
                counts[best] = count
    return side


def paired():
    a, b, c, low = split()
    g = graph("large")
    core = sorted(i for i in c if len(g[i]) == 499)
    standard_low = low_order()[0]
    for base, border in families():
        sub = list(families(True, base | border))
        for k in range(124, 139):
            y = trim(base, b, k)
            x = min((trim(v, a, k) for v, r in sub if len(r) <= k), key=len)
            early = (
                core[: 499 - k] + sorted((x | y) & low) + sorted(y & b) + sorted(x & a)
            )
            _, adj = suffix(x, y)
            delay = (low & adj.keys()) - set().union(*(g[i] for i in x | y))
            later = [i for i in standard_low if i not in adj and i not in x | y]
            later.extend(peel(adj, k, delay))
            yield f"paired_{k}", early + later + sorted(c - set(early)), len(early)
