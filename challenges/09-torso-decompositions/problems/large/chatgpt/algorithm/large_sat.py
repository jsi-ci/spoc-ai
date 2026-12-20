"""Small external-contact sets for the two satellite cliques of the large graph."""

from functools import lru_cache

from engine import graph, members
from large_solver import low_order, split


def cover_table(clique, allowed):
    """For every contact budget, maximize removable satellite vertices.

    Only allow prefix vertices with all external contacts inside 'allowed'.
    Components of this bipartite graph are independent. In each, enumerate
    unions of non-singleton neighbourhoods, then buy the most productive
    remaining singleton contacts. Combine the component tables by knapsack.
    """
    g = graph("large")
    ext = {i: frozenset(g[i] - clique) for i in clique if g[i] - clique <= allowed}
    free = {i for i in ext if not ext[i]}
    table = {0: free}
    todo = set(ext) - free
    while todo:
        component = {min(todo)}
        todo -= component
        contacts = set(ext[min(component)])
        while True:
            new = {i for i in todo if contacts & ext[i]}
            if not new:
                break
            todo -= new
            component |= new
            contacts.update(*(ext[i] for i in new))
        multi = {ext[i] for i in component if len(ext[i]) > 1}
        patterns = {frozenset()}
        for edge in sorted(multi, key=lambda x: (-len(x), sorted(x))):
            patterns |= {p | edge for p in patterns}
        single = {u: {i for i in component if ext[i] == {u}} for u in contacts}
        local = {}
        for active in sorted(patterns, key=lambda x: (len(x), sorted(x))):
            kept = {i for i in component if ext[i] <= active}
            size = len(active)
            order = sorted(contacts - active, key=lambda u: (-len(single[u]), u))
            for u in [None] + order:
                if u is not None:
                    kept = kept | single[u]
                    size += 1
                if size not in local or len(kept) > len(local[size]):
                    local[size] = kept
        merged = {}
        for p, t in table.items():
            for q, v in local.items():
                if p + q not in merged or len(t) + len(v) > len(merged[p + q]):
                    merged[p + q] = t | v
        table = merged
    return table


def cut(table, size, k):
    if k >= size - 1:
        return []
    for cost in sorted(table):
        need = size + cost - k - 1
        if len(table[cost]) > need:
            # Leave at least one vertex within the purchased contacts, to
            # start the suffix without increasing the boundary.
            return sorted(table[cost])[:need]
    return None


@lru_cache(None)
def tables():
    a, b, c, _ = split()
    return cover_table(a, c), cover_table(b, c)


@lru_cache(None)
def after_low():
    a, b, c, _ = split()
    low, adj, live = low_order()
    # A before B. When A is gone all of its external contacts are joined.
    first = {i: set(members(adj[i] & live)) - a for i in a}
    around = set().union(*first.values())
    second = {
        i: (set(members(adj[i] & live)) & c) | (around & c if i in around else set())
        for i in b
    }
    return first, second


def grow(rows, dropped):
    """Peel a clique, preferring vertices that add the fewest contacts."""
    seen = set().union(*(rows[i] for i in dropped))
    todo = set(rows) - set(dropped)
    order = []
    while todo:
        extra = {v: rows[v] - seen for v in todo}
        ready = sorted(v for v in todo if not extra[v])
        if not ready:
            smallest = min(map(len, extra.values()))
            freq = {}
            for v, edge in extra.items():
                if len(edge) == smallest:
                    f = frozenset(edge)
                    freq[f] = freq.get(f, 0) + 1
            v = min(
                (v for v in extra if len(extra[v]) == smallest),
                key=lambda v: (-freq[frozenset(extra[v])], v),
            )
            seen.update(extra[v])
            continue
        order.extend(ready)
        todo.difference_update(ready)
    return order


def make(k):
    a, b, c, _ = split()
    ta, tb = tables()
    prefix_a = cut(ta, len(a), k)
    prefix_b = cut(tb, len(b), k)
    if prefix_a is None or prefix_b is None:
        return None
    private = sorted(i for i in c if len(graph("large")[i]) == 499)[: 499 - k]
    prefix = private + prefix_b + prefix_a
    first, second = after_low()
    order = (
        prefix
        + low_order()[0]
        + grow(first, prefix_a)
        + grow(second, prefix_b)
        + sorted(c - set(private))
    )
    return order, len(prefix)


def candidates():
    for k in range(298, 161, -2):
        result = make(k)
        if result is not None:
            yield f"cover_{k}", *result
