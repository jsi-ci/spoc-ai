"""Cut and column generation for the two extreme ships in ESA SpOC 2.

Run from the project root using python reduce.py.  This routine does not
evaluate a fleet. It provides sparse arc sets for a subsequent integer search.
0 and 1 designate actual ships 0 and 11. Edge IDs use database.npz row order.
The model restricts paths to be simple and mutually disjoint except at the
destination. Its LP value is not a bound for unrestricted ESA solutions.
"""

import os

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

from pathlib import Path
from time import perf_counter

import highspy as hi
import networkx as nx
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order, dijkstra, maximum_flow


def reduce_graph(database="data/spoc2/wormholes/database.npz", output="dual"):
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=True)
    t0 = perf_counter()
    with np.load(database) as x:
        a, b = x["edges"].T
        m, v = (x["meanvar"].astype("f").astype(float) * [1000, 10000]).T
        o = x["origins"][[0, -1]]
        d = int(x["destination"].item())
        delays = x["delays"].astype("f").astype(float)
        goal = (delays[-1] - delays[0] - 1) * 1000
    n = 10001
    M = len(a)
    # First 2*n rows are in-flow minus out-flow. Node 0 is a virtual
    # source with a free arc to each allowed origin. The next n rows cap
    # the joint out-flow at one. Then signed time and two minimax rows.
    rhs = np.zeros(3 * n + 3)
    rhs[: 2 * n : n] = -1
    rhs[d : 2 * n : n] = 1
    rhs[2 * n : 3 * n] = 1
    rhs[-3] = -goal

    def easy_edges(s, i, depth=7, threshold=0.22):
        """Short dynamic programs prioritize inexpensive arcs for the first master."""
        w = v - 0.61 * s * m
        k = np.flatnonzero(
            (w < 3.0) | (np.isin(a, o[i]) & (w < 10)) | ((b == d) & (w < 15))
        )
        aa = a[k]
        bb = b[k]
        ww = w[k]

        def chain(a, b):
            path = np.zeros(n)
            for _ in range(depth):
                val = ww + path[b]
                nxt = np.full(n, 4.0)
                np.minimum.at(nxt, a, val)
                path = np.clip(nxt, -1.8, 2.0)
                path[d] = 0
                path[o[i]] = 0
            return path

        before = chain(bb, aa)
        after = chain(aa, bb)
        z = before[aa] + ww + after[bb]
        keep = (
            (z < threshold) | (np.isin(aa, o[i]) & (z < 6.5)) | ((bb == d) & (z < 13.8))
        )
        return k[keep & (aa != d)]

    def get_core(i, f, rc, data, name):
        """Minimum reduced cost of a walk containing each candidate arc."""
        k = np.flatnonzero((rc < 1.0) & (a != d))
        rc = np.maximum(rc, 0.0)
        g = csr_matrix((rc[k], (a[k], b[k])), shape=(n, n))
        t = dijkstra(g.T, indices=d, directed=True, min_only=True)
        h = csr_matrix(
            (
                np.r_[rc[k], np.maximum(0, data["orcs"])],
                (np.r_[a[k], np.zeros(14, dtype=int)], np.r_[b[k], o[i]]),
            ),
            shape=(n, n),
        )
        p = dijkstra(h, indices=0, directed=True, min_only=True)
        gain = p[a[k]] + rc[k] + t[b[k]]
        idx = k[gain < 1.0]
        dif = gain[gain < 1.0]
        np.savez(
            directory / f"{name}_{i}.npz",
            l=idx,
            flow=f[idx],
            rc=rc[idx],
            price=dif,
            u=data["u"],
            bound=data["bound"],
            origins=data["origins"],
            orcs=data["orcs"],
        )

    # Stage one prices all arcs after explicit cycle cuts. Use its short
    # reduced-cost walks to seed a second LP with rooted connectivity cuts.
    def run_stage(strong):
        h = hi.Highs()
        h.setOptionValue("threads", 1)
        h.setOptionValue("output_flag", False)
        h.setOptionValue("simplex_strategy", 1)
        lb = rhs.copy()
        lb[2 * n :] = -np.inf
        h.addRows(len(rhs), lb, rhs, 0, [], [], [])
        h.addCol(1, 0, np.inf, 2, [len(rhs) - 2, len(rhs) - 1], [-1, -1])

        def addcols(A, c):
            A = A.tocsc()
            k = A.shape[1]
            lo = h.getNumCol()
            h.addCols(
                k,
                c,
                np.zeros(k),
                np.full(k, np.inf),
                A.nnz,
                A.indptr,
                A.indices,
                A.data,
            )
            return np.arange(lo, lo + k)

        pool = []
        ocol = []
        for i in [0, 1]:
            src = o[i] + i * n
            k = len(src)
            A = coo_matrix(
                (
                    np.r_[np.ones(k), -np.ones(k)],
                    (np.r_[src, np.full(k, i * n)], np.tile(np.arange(k), 2)),
                ),
                shape=(len(rhs), k),
            )
            ocol.append(addcols(A, np.zeros(k)))
            pool.append(np.zeros(M, dtype=np.int32))

        class Separator:
            """A simple path visiting gate in S must cross the boundary of S.

            The row is outgoing flow at gate minus outgoing cut flow <= 0. Keep
            the coefficients for later columns and include cut duals in pricing.
            Scaled integer max flows find candidates, checked with unrounded flow.
            """

            def __init__(self):
                self.cuts = []
                self.seen = set()

            def column(self, i, l):
                ii = []
                jj = []
                vv = []
                for row, ship, isin, gate in self.cuts:
                    if ship != i:
                        continue
                    j = np.flatnonzero(isin[a[l]])
                    if not len(j):
                        continue
                    v = (a[l[j]] == gate).astype(int) - (~isin[b[l[j]]])
                    k = np.flatnonzero(v)
                    if len(k):
                        ii.append(np.full(len(k), row))
                        jj.append(j[k])
                        vv.append(v[k])
                if len(ii):
                    return coo_matrix(
                        (np.concatenate(vv), (np.concatenate(ii), np.concatenate(jj))),
                        shape=(h.getNumRow(), len(l)),
                    )
                return None

            def red(self, u, i):
                ans = np.zeros(M)
                for row, ship, isin, gate in self.cuts:
                    if ship != i or abs(u[row]) <= 1e-10:
                        continue
                    j = np.flatnonzero(isin[a])
                    ans[j] -= u[row] * ((a[j] == gate).astype(int) - (~isin[b[j]]))
                return ans

            def __call__(self, x, i):
                l = np.flatnonzero(pool[i])
                z = x[pool[i][l]]
                k = l[z > 1e-7]
                f = z[z > 1e-7]
                nodes = np.unique(np.r_[a[k], b[k]])
                comp = np.zeros(n, dtype="i")
                comp[nodes] = np.arange(len(nodes))
                ao = comp[a[k]]
                bo = comp[b[k]]
                sink = comp[d]
                scale = 1000000
                W = csr_matrix(
                    (np.rint(f * scale).astype(int), (ao, bo)),
                    shape=(len(nodes), len(nodes)),
                )
                dep = np.bincount(ao, weights=f, minlength=len(nodes))
                count = 0
                checked = np.zeros(len(nodes), bool)
                for j in np.argsort(-dep):
                    if j == sink or checked[j] or dep[j] < 1e-6:
                        continue
                    mf = maximum_flow(W, j, sink)
                    if mf.flow_value / scale >= dep[j] - 2e-6:
                        continue
                    R = W - mf.flow
                    R.eliminate_zeros()
                    side = breadth_first_order(R, j, return_predecessors=False)
                    checked[side] = True
                    gate = nodes[side[np.argmax(dep[side])]]
                    isin = np.zeros(n, dtype=bool)
                    isin[nodes[side]] = True
                    key = (i, gate, tuple(sorted(nodes[side])))
                    if key in self.seen:
                        continue
                    v = (a[l] == gate).astype(int) - (isin[a[l]] & ~isin[b[l]])
                    if v @ z < 1e-7:
                        continue
                    self.seen.add(key)
                    self.cuts.append((h.getNumRow(), i, isin, gate))
                    jj = np.flatnonzero(v)
                    h.addRow(-np.inf, 0, len(jj), pool[i][l[jj]], v[jj].astype(float))
                    count += 1
                return count

        sep = Separator()

        def add_edges(i, l):
            s = 1 - 2 * i
            k = len(l)
            rid = np.r_[
                a[l] + i * n,
                b[l] + i * n,
                a[l] + 2 * n,
                np.full(k, len(rhs) - 3),
                np.full(k, len(rhs) - 2 + i),
            ]
            val = np.r_[-np.ones(k), np.ones(2 * k), -s * m[l], v[l]]
            A = coo_matrix(
                (val, (rid, np.tile(np.arange(k), 5))), shape=(h.getNumRow(), k)
            )
            q = sep.column(i, l)
            if q is not None:
                A = A + q
            pool[i][l] = addcols(A, np.zeros(k))

        for i in [0, 1]:
            if not strong:
                l = easy_edges(1 - 2 * i, i)
            else:
                with np.load(directory / f"filter_{i}.npz") as data:
                    l = data["l"][data["price"] < 0.45]
            add_edges(i, l)
            print("added", len(l), flush=True)

        def cuts(x, i):
            edge = np.flatnonzero((pool[i] > 0) & (x[pool[i]] > 1e-6))
            D = nx.DiGraph()
            for e in edge:
                D.add_edge(a[e], b[e], eid=e, w=1 - x[pool[i][e]])
            count = 0
            for comp in nx.strongly_connected_components(D):
                if len(comp) < 2:
                    continue
                for cy in nx.simple_cycles(D.subgraph(comp), length_bound=14):
                    arc = [D[j][k]["eid"] for j, k in zip(cy, cy[1:] + cy[:1])]
                    if sum(x[pool[i][arc]]) > len(arc) - 1 + 1e-7:
                        h.addRow(
                            -np.inf,
                            len(arc) - 1,
                            len(arc),
                            pool[i][arc],
                            np.ones(len(arc)),
                        )
                        count += 1
            return count

        for it in range(100):
            h.run()
            if h.getModelStatus() != hi.HighsModelStatus.kOptimal:
                raise RuntimeError(h.modelStatusToString(h.getModelStatus()))
            print(
                "strong",
                strong,
                "iteration",
                it,
                "relaxation",
                h.getObjectiveValue(),
                "elapsed",
                perf_counter() - t0,
                flush=True,
            )
            sol = h.getSolution()
            x = np.array(sol.col_value)
            u = np.array(sol.row_dual)
            rc = np.array(sol.col_dual)
            cnt = 0
            for i in [0, 1]:
                cnt += sep(x, i) if strong else cuts(x, i)
            if cnt:
                continue
            # Price all missing columns. Large batches are trimmed to the most
            # negative reduced cost per tail and per head, then priced again.
            prices = []
            for i in [0, 1]:
                s = 1 - 2 * i
                red = (
                    (u[i * n + a] - u[i * n + b])
                    - u[2 * n + a]
                    + s * u[3 * n] * m
                    - u[3 * n + 1 + i] * v
                )
                if strong:
                    red += sep.red(u, i)
                used = np.flatnonzero(pool[i])
                # Explicit cycles only involve arcs already in the master.
                if not strong:
                    red[used] = rc[pool[i][used]]
                prices.append(red)
                l = np.flatnonzero((red < -1e-7) & (pool[i] == 0) & (a != d))
                if len(l) > 7000:
                    order = l[np.argsort(red[l])]
                    _, j = np.unique(a[order], return_index=True)
                    _, k = np.unique(b[order], return_index=True)
                    l = np.union1d(order[j], order[k])
                if len(l):
                    add_edges(i, l)
                cnt += len(l)
            if not cnt:
                break
        else:
            raise RuntimeError("Pricing did not converge")
        for i in [0, 1]:
            l = np.flatnonzero(pool[i])
            flow = x[pool[i][l]]
            data = {
                "l": l,
                "flow": flow,
                "rc": rc[pool[i][l]],
                "u": u,
                "origins": x[ocol[i]],
                "orcs": rc[ocol[i]],
                "bound": h.getObjectiveValue(),
            }
            tag = "strong" if strong else "cuts"
            np.savez(directory / f"{tag}_{i}.npz", **data)
            f = np.zeros(M)
            f[l] = flow
            get_core(i, f, prices[i], data, "strongfilter" if strong else "filter")

    run_stage(False)
    run_stage(True)


if __name__ == "__main__":
    reduce_graph()
