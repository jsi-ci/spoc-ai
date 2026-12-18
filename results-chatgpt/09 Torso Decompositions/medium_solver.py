"""Combine independent partial orders through a fixed separator."""

import random
import json
from engine import bits, mask, members, eliminate
from medium_core import sparse, anchors, dense


def minimum_degree(vertices, live, rows, seed=0, noise=0, expansion=0):
    vertices = set(vertices)
    rng = random.Random(seed)
    unseen = mask(vertices)
    while vertices:
        v = min(
            vertices,
            key=lambda u: (
                (rows[u] & live).bit_count()
                + noise * rng.random()
                + expansion * (rows[u] & unseen).bit_count(),
                u,
            ),
        )
        live = eliminate(rows, live, v)
        unseen &= ~rows[v]
        vertices.remove(v)
        yield v


def baseline():
    for trial, (noise, expansion) in enumerate(
        [(0, 0), (2, 0), (0, 1), (3, 3), (20, 100), (500, 100)]
    ):
        a = bits("medium").copy()
        live = mask(set(sparse) | set(anchors))
        yield list(minimum_degree(sparse, live, a, trial, noise, expansion))


def extract(seq, table):
    """For each initial segment of the sparse order, record its total boundary."""
    a = bits("medium").copy()
    live = mask(set(sparse) | set(anchors))
    outside = mask(sparse)
    cap = len(anchors) - 1
    for j in range(len(seq) + 1):
        k = max(cap, (live ^ outside).bit_count() - 1)
        if k not in table or j > len(table[k][0]):
            table[k] = seq[:j], outside
        if j == len(seq):
            break
        v = seq[j]
        cap = max(cap, (a[v] & live & ~(1 << v)).bit_count())
        outside &= ~(a[v] | (1 << v))
        live = eliminate(a, live, v)


def compose(k, table):
    x, y = dense(k)
    seq, outside = max(
        (val for w, val in table.items() if w <= k), key=lambda q: len(q[0])
    )
    paid = max(0, len(sparse) + len(anchors) - k - 1 - len(seq))
    pay = list(members(outside))[:paid]
    rest = sorted(set(sparse) - set(pay) - set(seq))
    prefix = list(
        minimum_degree(pay, mask(set(sparse) | set(anchors)), bits("medium").copy())
    )
    p = x + prefix + y[: -len(anchors)] + seq + rest + list(anchors)
    return p, len(x) + len(prefix)


def generate(table, targets):
    for k in targets:
        p, t = compose(k, table)
        yield "anchor_" + str(k), p, t


def candidates():
    from cutsearch import compressed, P

    if not list(P.glob("open_*.json")):
        raise RuntimeError(
            "Missing subproblem cache. Run refine.py, relax.py and cutsearch.py first."
        )
    table = {}
    for seq in baseline():
        extract(seq, table)
    compressed(table)
    # Free the anchors when the whole dense half fits without a paid prefix.
    x, y = dense(150)
    assert not x
    seen = set()
    for path in sorted(P.glob("open_*.json")):
        seq = json.loads(path.read_text())
        if tuple(seq) not in seen:
            seen.add(tuple(seq))
            yield path.stem, y[: -len(anchors)] + seq, 0
    best = min(k for k in table if len(table[k][0]) == len(sparse))
    yield from generate(table, range(best, 6, -1))
