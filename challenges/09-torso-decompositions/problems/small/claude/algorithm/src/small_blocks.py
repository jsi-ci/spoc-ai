"""Small graph, decomposition by grid block: optimise every (grid, width) pair independently with restarts,
recombine the pieces on the full graph and submit the combined order.   python small_blocks.py <seconds> <seed>"""
import sys, time
import numpy as np
import networkx as nx
from archive import Archive, select
from common import *
from wsa import Quotient, wsa, topo_from_par

A = Archive('small'); n = A.n; tend = time.time() + float(sys.argv[1]); rs = np.random.default_rng(int(sys.argv[2]))
G = nx.Graph([(v, u) for v in range(n) for u in range(n) if u > v and (int(A.adj[v, u >> 6]) >> (u & 63)) & 1])
blocks = sorted((sorted(b) for b in nx.biconnected_components(G) if len(b) > 2), key=len, reverse=True)
grid = {v: i for i, b in enumerate(blocks) for v in b}
# every tree vertex is assigned to its nearest grid
part = dict(grid); fr = list(grid)
while fr:
    nf = []
    for v in fr:
        for u in G[v]:
            if u not in part:
                part[u] = part[v]; nf.append(u)
    fr = nf
parts = [sorted(v for v in G if part[v] == i) for i in range(len(blocks))]
print('grids', [int(round(len(b) ** .5)) for b in blocks], 'part sizes', [len(p) for p in parts], flush=True)


def arch_counts(w):
    t, o, c = A.load(); prof, md, par, d = profile_of_order(A.adj, o[w].astype(np.int64), A.W)
    od, th, M = order_from_parent(par.astype(np.int64), d.astype(np.int64), w)
    return [int(sum(1 for v in od[:th] if part[int(v)] == i)) for i in range(len(blocks))]


class Sub:
    def __init__(s, i):
        halo = sorted({u for v in parts[i] for u in G[v]} - set(parts[i]))       # far ends of the cut bridges
        s.vs = parts[i] + halo; ix = {v: j for j, v in enumerate(s.vs)}; m = len(s.vs); s.np = len(parts[i])
        s.adj = np.zeros((m, (m + 63) // 64), np.uint64)
        for v in s.vs:
            for u in G[v]:
                if u in ix:
                    s.adj[ix[v], ix[u] >> 6] |= np.uint64(1) << np.uint64(ix[u] & 63)
        s.Q = Quotient(s.adj)


subs = [Sub(i) for i in range(len(blocks))]
cnt = {w: arch_counts(w) for w in range(2, 15)}
best = {(i, w): (10 ** 9, None) for i in range(len(blocks)) for w in range(2, 15)}
hits = {}
rnd = 0
while time.time() < tend:
    rnd += 1
    for i, s in enumerate(subs):
        k = int(round(len(blocks[i]) ** .5))
        for w in range(2, k):
            if time.time() > tend: break
            sd = int(rs.integers(1 << 30)); m = len(s.vs)
            if best[i, w][1] is not None and rnd % 2 == 0:
                q0 = best[i, w][1]
            else:
                lab = greedy_order(s.adj, sd, 0); g = filled_graph(s.adj, lab); r0 = None
                for v in range(m):
                    q = mcs_order(g, v, sd); t = profile_of_order(s.adj, q, 20)[0]
                    if r0 is None or t.sum() < r0[0]: r0 = (t.sum(), q)
                q0 = r0[1]
            lev = [x for x in range(max(1, w - 1), w + 4)]
            lam = np.array([1. if x == w else (.15 if x < w else .35 / (x - w)) for x in lev]); tw = np.array([1. if x == w else 0. for x in lev])
            T0 = float(np.exp(rs.uniform(np.log(.6), np.log(4))))
            r = wsa(s.Q.adj, s.Q.c, s.Q.mask, s.Q.HW, s.Q.contract(q0), np.array(lev, np.int32), lam, 0., T0, .12,
                    int(rs.choice([5e6, 2e7])), sd, 500, float(rs.choice([0., .02])), 20, tw)
            od = s.Q.expand(topo_from_par(r[0])); tt = int(profile_of_order(s.adj, od, 20)[0][w])
            if tt < best[i, w][0]:
                best[i, w] = (tt, od); hits[i, w] = 1
            elif tt == best[i, w][0]:
                hits[i, w] += 1
    print(f'round {rnd}', flush=True)
    for w in range(2, 15):
        b = [best[i, w][0] if best[i, w][1] is not None else 0 for i in range(len(blocks))]
        flag = ' <-- better' if any(x < y for x, y in zip(b, cnt[w])) else ''
        print(' w', w, 'blocks', b, 'sum', sum(b), 'archive', cnt[w], sum(cnt[w]), 'hits', [hits.get((i, w), 0) for i in range(len(blocks))], flag, flush=True)
