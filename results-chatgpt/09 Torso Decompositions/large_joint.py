"""Contact budgets in the large graph via a tree decomposition of a bipartite graph."""

from functools import lru_cache
import networkx as nx
from large_solver import split, low_order
from engine import graph, members, mask


def convolve(left, right):
    result = {}
    for p, x in left.items():
        for q, y in right.items():
            val = x + y
            if val > result.get(p + q, -1):
                result[p + q] = val
    return result


@lru_cache(None)
def exposure(clique_size, forbidden):
    """For each p, maximize covered rows having at most p outside contacts.

    The bipartite vertex bits are whether a row is covered and whether a
    contact is bought. A selected row requires all incident contacts.
    """
    a, b, c, low = split()
    clique = a if clique_size == 300 else b
    allowed = c | (b - forbidden) if clique == a else (a | c | low) - forbidden
    rows = graph("large")
    ext = {i: rows[i] - clique for i in clique if rows[i] - clique <= allowed}
    rel = nx.Graph()
    rel.add_edges_from((i, j) for i in sorted(ext) for j in sorted(ext[i]))
    free = {i for i in ext if not ext[i]}
    n = len(rows)
    score = 1 << n
    # In a packed value, the upper bits encode count and lower bits the
    # witness set. Subtrees contribute disjoint sets, so values simply add.
    w, tree = nx.approximation.treewidth_min_fill_in(rel)
    assert w <= 8
    root = max(tree, key=len)

    def visit(bag, parent):
        sep = bag & parent
        children = [
            (mask(other & bag), visit(other, bag))
            for other in tree[bag]
            if other != parent
        ]
        local_rows = mask((bag - parent) & clique)
        local_cost = mask(bag - parent - clique)
        req = [(1 << i, mask(ext[i] & bag)) for i in bag & clique]
        boundary = mask(sep)
        out = {}
        options = [0]
        for v in sorted(bag):
            options.extend([bits | (1 << v) for bits in options])
        for bits in options:
            if any(bits & bit and bits & need != need for bit, need in req):
                continue
            paid = (bits & local_cost).bit_count()
            take = bits & local_rows
            table = {paid: take.bit_count() * score + take}
            for shared, child in children:
                table = convolve(table, child.get(bits & shared, {}))
                if not table:
                    break
            if not table:
                continue
            best = out.setdefault(bits & boundary, {})
            for cost, val in table.items():
                if val > best.get(cost, -1):
                    best[cost] = val
        return out

    table = visit(root, frozenset())[0]
    return {p: free | set(members(x & (score - 1))) for p, x in table.items()}


def prefix(table, size, k, spare=0):
    for p, covered in sorted(table.items()):
        need = size + p - k - 1
        if len(covered) > need + spare:
            return set(sorted(covered)[:need])
    return None


def suffix(x, y, layers=1):
    """Peel unexposed low vertices first. Build the resulting small filled graph
    using open neighbourhoods of the remaining components, then peel satellites.
    """
    a, b, c, low = split()
    g = graph("large")
    border_x = set().union(*(g[i] for i in x)) - x
    border_y = set().union(*(g[i] for i in y)) - y
    assert not x & border_y and not y & border_x
    low = low - y - x
    pending = low & (border_y | border_x)
    for _ in range(layers):
        pending |= set().union(*(g[i] for i in pending)) & low
    unvisited = low - pending
    # Build the filled graph on the two residual satellites and their contacts.
    active = (a - x) | (b - y) | pending
    adj = {v: (g[v] & (active | c)) for v in active}

    def join(front):
        for v in active & front:
            adj[v] |= front
            adj[v].discard(v)

    join(border_x)
    join(border_y)
    order = []
    while unvisited:
        v = min(unvisited)
        unvisited.remove(v)
        queue = [v]
        front = set()
        for u in queue:
            front.update(g[u] & (active | c))
            add = unvisited & g[u]
            queue.extend(sorted(add))
            unvisited -= add
        order.extend(queue)
        join(front)
    return order, adj


def peel(adj, k, delay):
    while adj:
        v = min(adj, key=lambda v: (len(adj[v]) > k, v in delay, len(adj[v]), v))
        row = adj.pop(v)
        for u in row:
            if u in adj:
                adj[u] |= row
                adj[u].difference_update((v, u))
        yield v


def candidates():
    a, b, c, low = split()
    g = graph("large")
    core = sorted(i for i in c if len(g[i]) == 499)
    standard_low = low_order()[0]
    table_b = exposure(400, frozenset())
    for k in range(138, 191):
        y = prefix(table_b, 400, k)
        if y is None:
            continue
        x = prefix(exposure(300, frozenset(y)), 300, k)
        if x is None:
            continue
        private = core[: 499 - k]
        early = private + sorted(y) + sorted(x)
        _, adj = suffix(x, y)
        # Exposed leaves share low-degree neighbours. Keep those neighbours
        # until the leaves can be peeled, avoiding premature clique fill.
        delay = (low & adj.keys()) - set().union(*(g[i] for i in y))
        later = [i for i in standard_low if i not in adj]
        later.extend(peel(adj, k, delay))
        yield f"joint_{k}", early + later + sorted(c - set(private)), len(early)
