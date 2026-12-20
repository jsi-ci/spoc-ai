"""Clique-aware orders and low-width separators on ESA's large graph."""

from engine import bits, graph, mask, eliminate
from functools import lru_cache


@lru_cache(None)
def split():
    g = graph("large")
    groups = [
        set(i for i, row in enumerate(g) if x <= len(row) < x + 90)
        for x in (299, 399, 499)
    ]
    for c in groups:
        assert all(c <= g[i] | {i} for i in c)
    a, b, c = groups
    assert (len(a), len(b), len(c)) == (300, 400, 500)
    low = set(range(len(g))) - a - b - c
    return a, b, c, low


def min_degree(a, live, vertices, prefer=0):
    """Eliminate only the permitted vertices, leaving external anchors in place."""
    vertices = set(vertices)
    while vertices:
        if prefer:
            v = min(
                vertices,
                key=lambda u: (
                    (a[u] & live).bit_count(),
                    (a[u] & prefer).bit_count(),
                    u,
                ),
            )
        else:
            v = min(vertices, key=lambda u: ((a[u] & live).bit_count(), u))
        vertices.remove(v)
        yield v
        live = eliminate(a, live, v)


@lru_cache(None)
def low_order():
    a = bits("large").copy()
    live = (1 << len(a)) - 1
    order = list(min_degree(a, live, split()[3]))
    return order, a, live ^ mask(order)


def satellite(group, other, c, mode=0):
    """Build a nested series of cuts by paying once for shared external neighbours."""
    g = graph("large")
    ext = {i: g[i] - group for i in group}
    done = set()
    order = []
    costs = []
    left = set(group)
    while left:
        # Saturate all zero marginal cost choices.
        take = sorted(i for i in left if ext[i] <= done)
        if not take:
            possible = {}
            for i in left:
                new = frozenset(ext[i] - done)
                if new in possible:
                    continue
                count = sum(ext[j] - done <= new for j in g[min(new)] & left)
                penalty = len(new - c) * mode
                possible[new] = ((len(new) + penalty) / count, len(new), -count, i)
            best = min(possible, key=possible.get)
            done.update(best)
            continue
        for i in take:
            order.append(i)
            costs.append(len(group) - len(order) + len(done) - 1)
            left.remove(i)
    return order, costs


@lru_cache(None)
def plans(mode):
    a, b, c, l = split()
    return satellite(a, b, c, mode), satellite(b, a, c, mode)


def limit(plan, k, n):
    if n <= k + 1:
        return []
    order, costs = plan
    j = next((i for i, w in enumerate(costs) if w <= k), costs.index(min(costs)))
    return order[: j + 1]


def make(k, mode=10, method=0):
    a, b, c, l = split()
    pa, pb = plans(mode)
    qa = limit(pa, k, 300)
    qb = limit(pb, k, 400)
    qc = sorted(i for i in c if len(graph("large")[i]) == 499)[: 499 - k]
    early = qc + qb + qa
    # In this construction the early vertices have no low neighbours for
    # high k. For arbitrary cuts redo the low fill when it intersects them.
    low, after, live = low_order()
    if any((graph("large")[i] & l) for i in early):
        adj = bits("large").copy()
        live = (1 << len(adj)) - 1
        for i in early + low:
            live = eliminate(adj, live, i)
    else:
        adj = after.copy()
        for i in early:
            live = eliminate(adj, live, i)
    rest = (a | b | c) - set(early)
    suffix = []
    if method == 0:
        suffix = list(min_degree(adj, live, rest))
    else:
        for x in [a, b, c] if method == 1 else [b, a, c]:
            q = list(min_degree(adj, live, x & rest))
            live ^= mask(q)
            suffix += q
    return early + low + suffix, len(early)


def candidates():
    for k in range(499, 123, -5):
        p, t = make(k)
        yield "satellite_" + str(k), p, t
    from large_alt import candidates as merged

    yield from merged()
    from large_sat import candidates as contacts
    from large_joint import candidates as joint
    from large_bridge import candidates as single, paired

    yield from contacts()
    yield from joint()
    yield from single()
    yield from paired()
