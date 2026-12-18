"""Merged high-degree region search on ESA’s large graph.

For a proposed interior S in the low-degree region, the suffix is S
plus its open neighbourhood B. Seek many vertices and few neighbours
using weighted closures. Restrict allowable clique contacts to reveal
points hidden between the supported extrema of that trade-off.
"""

from pathlib import Path
from heapq import heappop, heappush, heapify
import igraph as ig


class InteriorSearch:
    def __init__(self):
        path = (
            Path(__file__).resolve().parent
            / "official"
            / "data"
            / "spoc3"
            / "torso"
            / "hard.gr"
        )
        g = ig.Graph.Read_Edgelist(str(path), directed=False)
        self.n = n = g.vcount()
        self.adj = [set(g.neighbors(i)) for i in range(n)]
        core = g.coreness()
        self.cliques = [{i for i in range(n) if core[i] == c} for c in (299, 399, 499)]
        self.low = set(range(n)).difference(*self.cliques)
        low = sorted(self.low)
        components = [
            {low[i] for i in cc} for cc in g.subgraph(low).connected_components()
        ]
        # These components have few clique neighbours relative to size.
        self.hubs = [
            self.border(cc) & self.cliques[-1]
            for cc in components
            if len(cc) >= 30 and len(cc) > 2 * len(self.border(cc))
        ]
        self.hubs.sort(key=lambda h: (-len(h), sorted(h)))
        self.private = [sorted(i for i in c if self.adj[i] <= c) for c in self.cliques]
        self.linked = [
            sorted(c - set(p), key=lambda i: (len(self.adj[i]), i))
            for c, p in zip(self.cliques, self.private)
        ]

        # Source-facing copies represent S. Sink-facing copies represent
        # its closed neighbourhood. Infinite arcs enforce the implication.
        self.src, self.sink = 2 * n, 2 * n + 1
        links = [(self.src, i) for i in low]
        links += [(n + i, self.sink) for i in range(n)]
        links += [(i, n + j) for i in low for j in sorted(self.adj[i] | {i})]
        self.graph = ig.Graph(2 * n + 2, links, directed=True)
        self.fixed = len(links) - n - len(low)

    def border(self, interior):
        return set().union(*(self.adj[i] for i in interior)) - interior

    def closure(self, gain, cost, forbidden):
        """Maximize gain*|S| - cost*|B| by a minimum cut."""
        huge = 10**9
        m = len(self.low)
        caps = [gain + cost] * m + [cost] * self.n + [huge] * self.fixed
        for i in forbidden:
            caps[m + i] = huge
        cut = self.graph.st_mincut(self.src, self.sink, capacity=caps)
        return set(cut.partition[0]) & self.low

    def envelope(self, forbidden):
        # Repeatedly price a new neighbour at the chord slope between
        # two known points. Stop if the chord supports the upper hull.
        root = self.closure(1, 2 if forbidden else 0, forbidden)
        if not root:
            return
        yield root
        stack = [(0, 0, len(root), len(self.border(root)))]
        while stack:
            a, b, c, d = stack.pop()
            if d <= b + 1:
                continue
            gain, cost = d - b, c - a
            s = self.closure(gain, cost, forbidden)
            if len(s) in (a, c):
                continue
            w = len(self.border(s))
            if len(s) * gain - cost * w <= a * gain - cost * b:
                continue
            yield s
            stack.extend([(a, b, len(s), w), (len(s), w, c, d)])

    def pool(self):
        allow = {frozenset()}
        for h in self.hubs:
            allow |= {x | h for x in allow}
        all_hubs = set().union(*self.hubs)
        best = {}
        for keep in sorted(allow, key=lambda x: (-len(x), sorted(x))):
            for s in self.envelope(all_hubs - keep):
                w = len(self.border(s))
                if w <= 180 and (w not in best or len(s) > len(best[w])):
                    best[w] = s
        return best

    def interior_order(self, interior):
        """Partial elimination with the boundary reserved until the end."""
        live = {i: self.adj[i].copy() for i in interior}
        heap = [(len(row), i) for i, row in live.items()]
        heapify(heap)
        order, peak = [], 0
        while live:
            degree, v = heappop(heap)
            if v not in live or degree != len(live[v]):
                continue
            row = live.pop(v)
            order.append(v)
            peak = max(peak, degree)
            for u in row:
                if u in live:
                    live[u] |= row
                    live[u].difference_update((v, u))
                    heappush(heap, (len(live[u]), u))
        return order, peak

    def generate(self):
        best_size = -1
        for count, s in sorted(self.pool().items()):
            if len(s) <= best_size:
                continue
            best_size = len(s)
            b = self.border(s)
            order, peak = self.interior_order(s)
            width = max(count - 1, peak)
            # Extra private clique vertices fit into the final bag for free.
            b.update(self.private[-1][: width + 1 - count])
            prefix = sorted(self.low - s - b)
            for group in self.private + self.linked:
                prefix.extend(i for i in group if i not in b)
            yield (f"closure_{count}_{len(s)}", prefix + order + sorted(b), len(prefix))


def candidates():
    yield from InteriorSearch().generate()
