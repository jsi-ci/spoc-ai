"""Dense-side separator search for the medium instance.

A candidate here is a partial order on at most 362 of 1,399 vertices.
Only the caller composes a full permutation and sets a threshold.
"""

from functools import lru_cache
from pathlib import Path
import random
import subprocess
import tempfile

from engine import DATA, graph, members

# A scan of cross edges in first-appearance order exposes an eight-vertex
# separator between the two regions. The dense kernel works in this indexing.
first = list(dict.fromkeys(map(int, (DATA / "medium.gr").read_text().split())))
vertices = first[:370]
d = len(vertices)
sparse = set(first[d:])
g = graph("medium")
idx = {v: i for i, v in enumerate(vertices)}
anchors = [v for v in vertices if g[v] & sparse]
assert len(anchors) == 8 and len(sparse) == 1029
anchor_mask = sum(1 << idx[v] for v in anchors)
rows = [sum(1 << idx[u] for u in g[v] if u in idx) | (1 << idx[v]) for v in vertices]
for i in members(anchor_mask):
    rows[i] |= anchor_mask
cache = Path(__file__).with_name("dense_plans.txt")


def walk(expansion, noise, seed):
    """Grow a protected region, balancing fill degree and boundary growth."""
    rng = random.Random(seed)
    bits = rows[:]
    live = (1 << d) - 1
    free = live ^ anchor_mask
    order = []
    peak = 0
    outside = free
    yield anchor_mask.bit_count() - 1, order, outside
    # A thin chain of almost-cliques attached to the denser graph.
    chain = [*range(22), *range(59, 63), *range(87, 92), *range(116, 120)]
    chain.remove(2)  # This is an anchor.
    while free:
        if seed >= 8 and len(order) < len(chain):
            v = chain[len(order)]
        else:
            v = min(
                members(free),
                key=lambda x: (
                    (bits[x] & live).bit_count()
                    + expansion * (rows[x] & outside).bit_count()
                    + noise * rng.random()
                ),
            )
        flag = 1 << v
        live ^= flag
        free ^= flag
        outside &= ~rows[v]
        bag = bits[v] & live
        peak = max(peak, bag.bit_count())
        for u in members(bag):
            bits[u] |= bag
        order.append(v)
        yield max(peak, live.bit_count() - outside.bit_count() - 1), order, outside


@lru_cache(None)
def table():
    plans = {}
    schedules = [
        (0, 0.1),
        (0, 3),
        (0, 7),
        (0.2, 2),
        (1, 4),
        (2, 5),
        (100, 1),
        (100, 400),
        (0, 0.1),
        (1, 3),
        (100, 0.1),
        (100, 170),
    ]
    for trial, (w, noise) in enumerate(schedules):
        for k, seq, uncovered in walk(w, noise, trial):
            if k not in plans or len(seq) > len(plans[k][0]):
                plans[k] = (seq[:], uncovered)
    for k, seq, uncovered in read_cache():
        if k not in plans or len(seq) > len(plans[k][0]):
            plans[k] = (seq, uncovered)
    return plans


def dense(k):
    """Return a paid prefix and width-k suffix. The last eight are the anchors."""
    if k < len(anchors) - 1:
        raise ValueError("Frozen anchors require width >= 7")
    seq, uncovered = max(
        (val for cap, val in table().items() if cap <= k), key=lambda pair: len(pair[0])
    )
    # No vertex of the paid block touches seq. Its elimination cannot modify
    # the degrees in seq, and the final remainder has at most k+1 vertices.
    paid = max(0, d - k - 1 - len(seq))
    group = list(members(uncovered))[:paid]
    rest = sorted(set(range(d)) - set(group) - set(seq) - set(members(anchor_mask)))
    return [vertices[x] for x in group], [vertices[x] for x in seq + rest] + anchors


def regenerate():
    """Rebuild the deterministic cache with the native inner loops."""
    src = Path(__file__).with_name("dense_search.cpp")
    seed_order = list(walk(0, 0.1, 8))[-1][1]
    data = (
        "".join(f"{r:0370b}"[::-1] + "\n" for r in rows)
        + " ".join(map(str, seed_order))
        + "\n"
    )
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / "dense"
        subprocess.run(
            ["g++", "-std=c++17", "-O3", "-march=native", str(src), "-o", str(exe)],
            check=True,
        )
        s = subprocess.run(
            [str(exe), "365000", "94", "6", "12000", "850000"],
            input=data,
            text=True,
            check=True,
            capture_output=True,
        ).stdout
    # Keep the longest protected regions for progressively higher width caps.
    lines = sorted(
        s.splitlines(), key=lambda line: (int(line.split()[0]), -int(line.split()[1]))
    )
    kept = []
    longest = 0
    for line in lines:
        length = int(line.split()[1])
        if length > longest:
            longest = length
            kept.append(line)
    cache.write_text("\n".join(kept) + "\n")
    table.cache_clear()


def read_cache():
    if not cache.exists():
        regenerate()
    for line in cache.read_text().splitlines():
        k, length, *seq = map(int, line.split())
        assert len(seq) == length
        # Independently certify the width and boundary of the partial order.
        free = ((1 << d) - 1) ^ anchor_mask
        outside = free
        live = (1 << d) - 1
        bits = rows[:]
        for x in seq:
            flag = 1 << x
            assert free & flag
            free ^= flag
            outside &= ~rows[x]
            live ^= flag
            bag = bits[x] & live
            assert bag.bit_count() <= k
            for y in members(bag):
                bits[y] |= bag
        assert live.bit_count() - outside.bit_count() <= k + 1
        yield k, seq, outside


if __name__ == "__main__":
    regenerate()
