"""Construct torso orders from the eight square grids and their connecting tree."""

from collections import deque
from math import isqrt
from pathlib import Path


def distances(graph, start, allowed):
    d = {start: 0}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        for u in sorted(graph[v] & allowed):
            if u not in d:
                d[u] = d[v] + 1
                queue.append(u)
    return d


def grids(graph):
    """Recover square coordinates from 4-cycles and corner distances."""
    # The vertices on a 4-cycle are exactly the grid vertices in this instance.
    grid_vertices = {
        u
        for u in graph
        if any(
            len(graph[u] & graph[v]) >= 2 for w in graph[u] for v in graph[w] if u != v
        )
    }
    remaining = set(grid_vertices)
    while remaining:
        component = set(distances(graph, min(remaining), remaining))
        remaining -= component
        n = isqrt(len(component))
        (origin,) = (u for u in component if graph[u] - component)
        a = distances(graph, origin, component)
        other = min(
            u for u in component if a[u] == n - 1 and len(graph[u] & component) == 2
        )
        b = distances(graph, other, component)
        cell = {}
        for u in component:
            i = (a[u] - b[u] + n - 1) // 2
            j = a[u] - i
            cell[i, j] = u
        assert set(cell) == {(i, j) for i in range(n) for j in range(n)}
        yield n, cell


def root_at_attachment(graph, component, outside, natural, origin):
    """Chordal completion for natural, then peel simplicial vertices away from origin."""
    adj = {v: graph[v] & component for v in component}
    # First form the torso on this grid.
    for v in outside:
        nbr = adj.pop(v)
        for u in nbr:
            adj[u] = (adj[u] | nbr) - {u, v}
    # Keep filled edges at both endpoints while processing later vertices.
    alive = set(natural)
    for v in natural:
        alive.remove(v)
        nbr = adj[v] & alive
        for u in nbr:
            adj[u].update(nbr - {u})
    # Any chordal graph with at least two vertices has a simplicial vertex
    # other than a prescribed one. Only neighbours need reconsideration.
    queue = deque(natural)
    order = []
    while queue:
        v = queue.popleft()
        if v == origin or v not in adj:
            continue
        nbr = adj[v]
        if all(nbr - {u} <= adj[u] for u in nbr):
            order.append(v)
            del adj[v]
            for u in sorted(nbr):
                adj[u].remove(v)
                queue.append(u)
    assert set(adj) == {origin}
    return order + [origin]


def grid_order(graph, n, cell, k):
    origin = cell[0, 0]
    component = set(cell.values())
    if k >= n:
        # A row sweep, ending at the vertex incident to the linking tree.
        return [], [cell[p] for p in sorted(cell, reverse=True)]

    # A triangle with a k-vertex diagonal, plus a spare boundary vertex.
    # When k=n-1, two vertices at the neighbouring corner fit instead.
    interior = [cell[s - j, j] for s in range(k - 1) for j in range(s + 1)]
    diagonal = [cell[k - 1 - j, j] for j in range(k)]
    if k == n - 1:
        interior.append(cell[0, n - 1])
        diagonal.append(cell[1, n - 1])
    else:
        diagonal.append(cell[n - 1, n - 1])
    natural = interior + diagonal
    outside = sorted(component - set(natural))
    return outside, root_at_attachment(graph, component, outside, natural, origin)


def candidates():
    """One full ordering per integer target width 0 through 15."""
    graph = {}
    path = (
        Path(__file__).resolve().parent
        / "official"
        / "data"
        / "spoc3"
        / "torso"
        / "easy.gr"
    )
    for line in path.read_text().splitlines():
        u, v = map(int, line.split())
        graph.setdefault(u, set()).add(v)
        graph.setdefault(v, set()).add(u)
    squares = sorted(grids(graph))
    assert [n for n, _ in squares] == list(range(8, 16))
    tree = set(graph) - set().union(*(set(c.values()) for _, c in squares))
    # Reverse breadth-first order removes children before parents.
    twig = list(reversed(distances(graph, min(tree), tree)))
    assert len(twig) == len(tree)
    for k in range(squares[-1][0], 0, -1):
        prefix, suffix = [], []
        for n, cell in squares:
            early, late = grid_order(graph, n, cell, k)
            prefix.extend(early)
            suffix.extend(late)
        perm = prefix + suffix + twig
        yield f"grid_k{k}", perm, len(prefix)
    yield "grid_k0", perm, len(perm) - 1
