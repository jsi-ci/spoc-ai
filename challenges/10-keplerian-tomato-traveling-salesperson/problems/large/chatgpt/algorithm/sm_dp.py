"""Small-instance subset DP on a graph of orbital planes and altitude blocks.

Only partial routes are ranked internally. Every completed route goes directly
to the official evaluator and the CSV logger. Run from the project directory.
"""

import argparse
from bisect import bisect_right, insort
from functools import lru_cache
from time import perf_counter
import numpy as np
from timing import setup, leg, record, start


def bits(mask):
    while mask:
        q = mask & -mask
        yield q.bit_length() - 1
        mask ^= q


class Itineraries:
    """Static completion test. Each low-altitude triplet is one macro vertex."""

    def __init__(self, x, cross_limit=0.51, ordinary=0.178, jump=1.14):
        ordered = np.argsort(x[:, 2]).tolist()
        high = [i for i in ordered if x[i, 0] > 1e7]
        low = [i for i in ordered if x[i, 0] < 1e7]
        self.h = h = len(high)
        groups = [(i,) for i in high] + [tuple(low[k : k + 3]) for k in (0, 3, 6)]
        self.groups = groups
        self.n = n = len(groups)
        self.full = (1 << n) - 1
        self.low_mask = self.full ^ ((1 << h) - 1)
        self.near = [0] * n
        self.extra = [0] * n
        self.macro = {}
        for i, g in enumerate(groups):
            for target in g:
                self.macro[target] = i
            for j, r in enumerate(groups):
                if i == j or min(i, j) >= h:
                    continue
                di = min(abs(x[u, 2] - x[v, 2]) for u in g for v in r)
                # Generous filters. Timing and DV are checked on actual orbits.
                if (max(i, j) >= h and di < cross_limit) or di < ordinary:
                    self.near[i] |= 1 << j
                elif max(i, j) < h and di < jump:
                    self.extra[i] |= 1 << j

    def viable(self, mask, last, spare):
        # If both mission endpoints are low, four burns cross altitude and
        # one extra exception may be spent. Starting high or already having
        # spent that spare forces a low endpoint.
        allow_high_end = spare
        if not (mask & self.low_mask):
            if not spare:
                return False
            spare = False
        if not mask & (self.near[last] | (self.extra[last] if spare else 0)):
            return False
        # Test number of connected components after deleting visited nodes.
        rest, front = mask, 1 << last
        for _ in range(1 + int(spare)):
            while front:
                adj = 0
                for i in bits(front):
                    adj |= self.near[i]
                front = adj & rest
                rest ^= front
            if not rest:
                break
            front = rest & -rest
            rest ^= front
        if rest:
            return False
        # Only the endpoint may have degree one. One spare edge can supply
        # two missing incidences. This test is intentionally a relaxation.
        deficit, endpoint = 0, False
        subset = mask | (1 << last)
        for i in bits(mask):
            k = (self.near[i] & subset).bit_count()
            if k < 2:
                deficit += 2 - k
                endpoint |= allow_high_end or i >= self.h
                if deficit > 1 + 2 * spare:
                    return False
        return deficit - int(endpoint) <= 2 * spare

    @lru_cache(None)
    def choices(self, mask, last, spare):
        """Mask of successors for which a completion exists in the graph."""
        if not mask:
            return int(spare or last >= self.h)
        if not self.viable(mask, last, spare):
            return 0
        z = 0
        for i in bits(mask & (self.near[last] | (self.extra[last] if spare else 0))):
            keep = spare and not (self.extra[last] & (1 << i))
            if self.choices(mask ^ (1 << i), i, keep):
                z |= 1 << i
        return z


class Search:
    def __init__(self, x, level, cutoff, cross_limit, ordinary=0.178, jump=1.14):
        self.graph = Itineraries(x, cross_limit, ordinary, jump)
        self.cutoff = cutoff
        self.level = level
        self.method = f"subset-dp-{self.level}"
        self.cache = {}
        self.calls = self.hits = self.complete = 0
        self.best = float("inf")
        self.start = perf_counter()

    def extend(self, prefix, j, special):
        t, route, deps, durations = prefix
        if not route:
            return 0.0, (j,), (), ()
        i = route[-1]
        opts = self.cache.setdefault((i, j, special), [])
        k = bisect_right(opts, (t, float("inf")))
        if k and t <= opts[k - 1][1] < 1e5:
            _, d, u = opts[k - 1]
            self.hits += 1
        else:
            d, u = leg(i, j, t, self.level + 10 * special)
            self.calls += 1
            if d >= 1e5:
                return None
            insort(opts, (t, d, u))
        result = d + u, route + (j,), deps + (d,), durations + (u,)
        if len(result[1]) == 49:
            score = record("small", *result[1:], self.method)
            self.complete += 1
            self.best = min(self.best, score)
            return None
        return result if result[0] < self.cutoff else None

    @staticmethod
    def update(table, key, prefix):
        if prefix is not None and (key not in table or prefix[0] < table[key][0]):
            table[key] = prefix

    def search(self):
        g = self.graph
        # Keys: unvisited macro vertices, actual last tomato, spare exception.
        frontier = {(g.full, -1, False): (0.0, (), (), ())}
        for depth in range(g.n):
            following = {}
            pending = {}
            for (mask, i, spare), prefix in frontier.items():
                last = g.macro[i] if i >= 0 else None
                nxt = g.choices(mask, last, spare) if depth else mask
                for j in bits(nxt):
                    todo = mask ^ (1 << j)
                    keep = spare if depth else j >= g.h
                    if g.choices(todo, j, keep) and (
                        not depth or g.near[last] & (1 << j)
                    ):
                        for v in g.groups[j]:
                            tail = tuple(w for w in g.groups[j] if w != v)
                            p = self.extend(prefix, v, False)
                            if tail:
                                self.update(pending, (todo, v, keep, tail), p)
                            else:
                                self.update(following, (todo, v, keep), p)
                    # Explicitly allow a fast burn even on a near-plane arc.
                    if spare and max(j, last) < g.h and g.choices(todo, j, False):
                        v = g.groups[j][0]
                        self.update(
                            following, (todo, v, False), self.extend(prefix, v, True)
                        )
            # Finish each low block without interleaving other vertices.
            while pending:
                sub = {}
                for (todo, i, spare, tail), prefix in pending.items():
                    for special in range(1 + int(spare)):
                        keep = spare and not special
                        if not g.choices(todo, g.macro[i], keep):
                            continue
                        for v in tail:
                            left = tuple(w for w in tail if w != v)
                            p = self.extend(prefix, v, special)
                            if left:
                                self.update(sub, (todo, v, keep, left), p)
                            else:
                                self.update(following, (todo, v, keep), p)
                pending = sub
            frontier = following
            if depth % 3 == 0 or depth + 1 == g.n:
                print(
                    f"layer {depth + 1} prefixes {len(frontier)} transfers "
                    f"{self.calls} reused {self.hits} time "
                    f"{perf_counter() - self.start:.2f} s",
                    flush=True,
                )
        g.choices.cache_clear()
        print("evaluations", self.complete, "best", self.best, flush=True)
        return self.best


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level", type=int, default=1)
    parser.add_argument("--cutoff", type=float, default=120.0)
    parser.add_argument("--cross", type=float, default=0.51)
    parser.add_argument("--ordinary", type=float, default=0.178)
    parser.add_argument("--jump", type=float, default=1.14)
    a = parser.parse_args()
    start()
    Search(setup("small"), a.level, a.cutoff, a.cross, a.ordinary, a.jump).search()
