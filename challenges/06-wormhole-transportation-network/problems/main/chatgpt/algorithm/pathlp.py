"""Path relaxation and reachability cuts for the two limiting ships."""

import time
from collections import defaultdict

import highspy as hp
from scipy.sparse import coo_matrix, csr_matrix

from network import N, a, b, dest, goal, m, np, origins, v

INF = hp.kHighsInf
begin = time.monotonic()


def stamp():
    return round(time.monotonic() - begin, 3)


class Model:
    """One unit circulation per sign, closed via a dummy arc 105 -> origin.

    Adding N to the nodes of the second circulation keeps flow conservation
    separate while allowing a shared capacity per physical departure node.
    The extra 0.0006 in scaled time protects against summation roundoff.
    """

    def __init__(self, groups, target=goal + 0.0006):
        self.unresolved = 0
        self.groups = groups
        self.target = target
        e0, e1 = groups
        self.U = u = np.r_[
            a[e0], np.full(14, dest), a[e1], np.full(14, dest)
        ] + np.repeat([0, N], [len(e0) + 14, len(e1) + 14])
        self.T = t = np.r_[b[e0], origins[0], b[e1], origins[11]] + (u // N) * N
        self.M = m1 = np.r_[m[e0], np.zeros(14), -m[e1], np.zeros(14)]
        self.V = v1 = np.r_[v[e0], np.zeros(14), v[e1], np.zeros(14)]
        self.ids = j = np.arange(len(u), dtype=np.int32)
        self.out = defaultdict(list)
        for ii, x in enumerate(u):
            self.out[x].append(ii)
        h = self.h = hp.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("threads", 1)
        h.setOptionValue("solver", "simplex")
        n = len(u)
        h.addCols(
            n + 1,
            np.r_[np.zeros(n), 1],
            np.zeros(n + 1),
            np.full(n + 1, INF),
            0,
            [],
            [],
            [],
        )
        rows = np.r_[
            u,
            t,
            2 * N + u % N,
            np.full(n, 3 * N),
            3 * N + 1 + u // N,
            3 * N + 1,
            3 * N + 2,
            u // N + 3 * N + 3,
        ]
        cols = np.r_[j, j, j, j, j, n, n, j]
        vals = np.r_[np.ones(n), -np.ones(n), np.ones(n), -m1, v1, -1, -1, np.ones(n)]
        A = coo_matrix((vals, (rows, cols)), shape=(3 * N + 5, n + 1)).tocsr()
        ub = np.r_[np.zeros(2 * N), np.ones(N), -target, 0, 0, 501, 501]
        ub[N * 2 + dest] = 2
        lb = ub.copy()
        lb[2 * N :] = -INF
        self.add(A, lb, ub)
        self.add(
            csr_matrix(
                (
                    np.ones(np.sum(u % N == dest)),
                    (u[u % N == dest] // N, j[u % N == dest]),
                ),
                shape=(2, n + 1),
            ),
            np.ones(2),
            np.ones(2),
        )
        self.known = set()
        rev = {(int(x), int(y)) for x, y in zip(u, t)}
        cuts = []
        for x, y in rev:
            if x % N != dest and y % N != dest and (y, x) in rev:
                cuts.append((x, frozenset([x, y])))
        self.cuts(cuts)

    def add(self, A, lb, ub):
        use = np.flatnonzero(A.indptr[1:] != A.indptr[:-1])
        B = A[use]
        self.h.addRows(len(use), lb[use], ub[use], B.nnz, B.indptr, B.indices, B.data)

    def cuts(self, cuts):
        # If node k in S is visited, at least one arc must leave S.
        c = []
        r = []
        v0 = []
        n = 0
        for k, S in cuts:
            if (k, S) in self.known:
                continue
            self.known.add((k, S))
            for node in S:
                for j in self.out[node]:
                    z = int(node == k) - int(self.T[j] not in S)
                    if z:
                        c.append(j)
                        r.append(n)
                        v0.append(z)
            n += 1
        if n:
            A = coo_matrix((v0, (r, c)), shape=(n, len(self.U) + 1)).tocsr()
            self.add(A, np.full(n, -INF), np.zeros(n))
        return n

    def solve(self):
        h = self.h
        h.run()
        if h.getModelStatus() == hp.HighsModelStatus.kInfeasible:
            return None
        if h.getModelStatus() == hp.HighsModelStatus.kUnknown:
            # Heuristic search. Never extract a path from an unresolved relaxation.
            self.unresolved += 1
            return None
        if h.getModelStatus() != hp.HighsModelStatus.kOptimal:
            raise RuntimeError(h.modelStatusToString(h.getModelStatus()))
        return np.asarray(h.getSolution().col_value)[:-1]

    def separate(self, x, exact=False):
        """Try threshold components, then examine cuts of a Gomory-Hu tree.

        Conservation makes the undirected capacity twice the outgoing
        flow on a cut. Check every proposed inequality in directed form.
        """
        import igraph as ig

        U, T = self.U, self.T
        cuts = []
        edge = np.flatnonzero(x > 1e-7)
        total = np.bincount(U[edge], weights=x[edge], minlength=2 * N)
        for j in [0, 1]:
            e = edge[U[edge] // N == j]
            nodes = np.unique(U[e])
            root = dest + j * N
            ids = np.zeros(2 * N, int)
            ids[nodes] = np.arange(len(nodes))
            g = ig.Graph(len(nodes), list(zip(ids[U[e]], ids[T[e]])), directed=False)

            def test(S, e=e):
                if len(S) <= 2:
                    return
                vals = total[S]
                mx = vals.max()
                if mx < 1e-6:
                    return
                if x[e[np.isin(U[e], S) & ~np.isin(T[e], S)]].sum() + 1e-6 >= mx:
                    return
                s = frozenset(S)
                cuts.append((S[vals.argmax()], s))

            for thresh in [1e-7, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99999]:
                sub = g.subgraph_edges(
                    np.flatnonzero(x[e] > thresh).tolist(), delete_vertices=False
                )
                for cc in sub.connected_components():
                    if len(cc) > 2 and ids[root] not in cc:
                        test(nodes[cc])
            if exact:
                tree = g.gomory_hu_tree(capacity=x[e].tolist(), flow="cap")
                adj = tree.get_adjlist()
                prev = np.full(len(nodes), -1)
                Q = [int(ids[root])]
                for i in Q:
                    for l in adj[i]:
                        if prev[i] != l:
                            prev[l] = i
                            Q.append(l)
                treevals = np.zeros(len(nodes))
                for edge_t in tree.es:
                    a1, b1 = edge_t.tuple
                    treevals[a1 if prev[a1] == b1 else b1] = edge_t["cap"] * 0.5
                parts = [[i] for i in range(len(nodes))]
                for i in reversed(Q[1:]):
                    L = parts[i]
                    if len(L) > 2 and treevals[i] + 1e-6 < total[nodes[L]].max():
                        test(nodes[L])
                    parts[prev[i]].extend(L)
        return self.cuts(cuts)

    def relax(self, verbose=True, nit=40, exact=True):
        for it in range(nit):
            x = self.solve()
            if x is None:
                return
            value = self.h.getObjectiveValue()
            nc = self.separate(x, False)
            if not nc and exact:
                nc = self.separate(x, True)
            if verbose:
                print(
                    stamp(),
                    it,
                    value,
                    nc,
                    (x > 0.999999).sum(),
                    (x > 1e-6).sum(),
                    flush=True,
                )
            if nc == 0:
                break
        return x
