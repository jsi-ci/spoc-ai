#!/usr/bin/env python3
"""
Solver for ESA SpOC-2 "Wormhole Transportation Network" (Optimise platform).

Pipeline (details in README.md):
  0. label-correcting DP heuristic -> first complete solutions (baseline)
  1. two-ship min-max flow LP, column generation over all 2 x 2 x 1,998,600 columns
  2. subtour-elimination cuts (max-flow separation) -> certified lower bound for the complete problem
  3. reduced-cost / path filter: keep only arcs that a solution within GAP of the bound can use
  4. two parallel search processes on the exact two-ship MIP (HiGHS):
       a) joint branch-and-cut bursts with lazily added subtour cuts,
       b) exact repair (one ship fixed, the other re-optimised),
       c) exact large-neighbourhood search (part of both paths fixed, the rest solved to optimality)
  5. DP routing of the ten non-critical ships on the remaining nodes
Every complete solution is scored with the unmodified official UDP and appended to evaluations.csv.

Usage: python wormhole_solver.py [--out DIR] [--time SECONDS]      (needs ./data/spoc2/wormholes/database.npz)
"""
import argparse, csv, glob, json, multiprocessing as mp, os, pickle, queue, sys, time
T_START = time.time()
os.environ.setdefault("MPLBACKEND", "Agg")
import numpy as np, highspy
from numba import njit
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow, breadth_first_order, dijkstra

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results"); ap.add_argument("--time", type=float, default=3600, help="total wall-clock budget in seconds")
ap.add_argument("--gap", type=float, default=1.0, help="arc filter width above the lower bound (score units)")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--cut-pool", default="", help="optional pickle of extra subtour-elimination cuts (k, node set, u) to seed the MIP")
args, _ = ap.parse_known_args(); OUT = args.out; os.makedirs(OUT, exist_ok=True)
el = lambda: time.time() - T_START
def log(*a):
    s = f"[{el():8.2f}s] " + " ".join(str(x) for x in a); print(s, flush=True)
    with open(f"{OUT}/run.log", "a") as f: f.write(s + "\n")

# ------------------------------------------------------------------ data (score units: variance*1e4, mean*1e3)
db = np.load("data/spoc2/wormholes/database.npz")
E = db["edges"]; MV = db["meanvar"].astype(np.float32).astype(np.float64)     # the UDP casts to float32
src = E[:, 0].astype(np.int64); dst = E[:, 1].astype(np.int64); m = MV[:, 0] * 1e3; v = MV[:, 1] * 1e4
NE = len(src); N = 10001; D = int(db["destination"]); WINDOW = float(db["window"]); JUMPS = int(db["jump_limit"])
delay = db["delays"].astype(np.float32).astype(float); ORG = db["origins"]
okE = src != D                                  # leaving the destination is never useful
SH = (0, 11); SG = (1.0, -1.0)                  # the two critical ships: earliest (must gain time) / latest (must lose time)
NEED = (delay[11] - delay[0] - WINDOW) * 1e3    # total |time shift| ships 0 and 11 must achieve together
inf = highspy.kHighsInf
eid = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(src, dst))}

# ------------------------------------------------------------------ official evaluation + CSV log
sys.path.insert(0, os.path.join(HERE, "official"))
import udp_wormhole as official
UDP = official.udp
class Evaluator:
    def __init__(s):
        s.n = 0; s.best = np.inf; s.best_paths = None
        s.f = open(f"{OUT}/evaluations.csv", "w", newline=""); s.w = csv.writer(s.f)
        s.w.writerow(["evaluation", "elapsed_s", "stage", "score", "feasible", "origin_violations", "path_violations",
                      "window_constraint", "best_feasible_score", "hops_per_ship", "paths_ships_0_to_11"])
    def __call__(s, paths, stage):
        x = UDP.convert_to_chromosome([np.array(p) for p in paths])
        fit, ec1, ec2, ic = UDP.fitness(x)
        s.n += 1; ok = (ec1 == 0 and ec2 == 0 and ic <= 0)
        if ok and fit < s.best:
            s.best = float(fit); s.best_paths = [list(map(int, p)) for p in paths]
            np.save(f"{OUT}/best_chromosome.npy", x)
        s.w.writerow([s.n, f"{el():.3f}", stage, repr(float(fit)), int(ok), int(ec1), int(ec2), repr(float(ic)), repr(float(s.best)),
                      " ".join(str(len(p)) for p in paths), "|".join(" ".join(map(str, p)) for p in paths)])
        s.f.flush(); log(f"eval #{s.n} [{stage}] score {fit:.6f} feasible={ok} window {ic:.3e} | best {s.best:.6f}")
        return float(fit), ok
evaluate = Evaluator()

# ------------------------------------------------------------------ path helpers
def path_stats(p):
    """sum of means / variances of a path given without the destination node"""
    e = [eid[(a, b)] for a, b in zip(p, p[1:] + [D])]
    return m[e].sum(), v[e].sum()

@njit(cache=True)
def _dp(es, ed, ec, starts, H, forb, D, N):
    best = np.full((H + 1, N), np.inf); pe = np.full((H + 1, N), -1, np.int32)
    for s in starts:
        if not forb[s]: best[0, s] = 0.0
    for h in range(1, H + 1):
        b0 = best[h - 1]; b1 = best[h]
        for i in range(len(es)):
            a = es[i]; c = b0[a]
            if c == np.inf: continue
            b = ed[i]; c += ec[i]
            if c >= b1[b] or forb[b]: continue
            u = a; hh = h - 1; ok = True                       # keep the partial path elementary
            while True:
                if u == b: ok = False; break
                if hh == 0: break
                u = es[pe[hh, u]]; hh -= 1
            if ok: b1[b] = c; pe[h, b] = i
    return best, pe

def dp_route(ship, lo, hi, forb, lams=(0.5, 0.65), H=360, cmax=1.0):
    """low-variance elementary path of `ship` whose mean sum (1e-3 units) lies in [lo, hi]"""
    sg = 1.0 if lo > 0 else (-1.0 if hi < 0 else 0.0); R = lo if lo > 0 else (-hi if hi < 0 else 0.0)
    H = max(6, min(H, int(R / 1.1) + 12)); isO = np.zeros(N, bool); isO[ORG[ship]] = True
    bestp = (np.inf, None)
    for lam in (lams if sg else (0.0,)):
        c = v - lam * sg * m
        sel = okE & ~forb[src] & ((c < cmax) | isO[src] | (dst == D))
        i = np.where(sel)[0]; best, pe = _dp(src[i], dst[i], c[i], ORG[ship].astype(np.int64), H, forb, D, N)
        for h in range(1, H + 1):
            if not np.isfinite(best[h, D]): continue
            u = D; p = []
            for hh in range(h, 0, -1): j = i[pe[hh, u]]; u = int(src[j]); p.append(u)
            p = p[::-1]; mm, vv = path_stats(p)
            if lo <= mm <= hi and vv < bestp[0]: bestp = (vv, p)
    return bestp

def fill_others(p0, p11, old=None):
    """route ships 1..10 disjointly from ships 0 and 11 so that they arrive inside the window; reuse old routes when possible"""
    forb = np.zeros(N, bool); forb[p0] = True; forb[p11] = True
    mid = (delay[11] * 1e3 + path_stats(p11)[0] + delay[0] * 1e3 + path_stats(p0)[0]) / 2     # one common window of width 1
    lo_t = mid - WINDOW * 500; hi_t = mid + WINDOW * 500
    pad = 0.5; res = [None] * 12; res[0] = p0; res[11] = p11; todo = []
    for s in (1, 10, 2, 9, 3, 8, 4, 7, 5, 6):
        q = old[s] if old else None
        if q is not None and not forb[q].any() and lo_t + 0.01 <= delay[s] * 1e3 + path_stats(q)[0] <= hi_t - 0.01: res[s] = q; forb[q] = True
        else: todo.append(s)
    for s in todo:
        _, q = dp_route(s, lo_t + pad - delay[s] * 1e3, hi_t - pad - delay[s] * 1e3, forb)
        if q is None: return None
        res[s] = q; forb[q] = True
    return res

# ------------------------------------------------------------------ LP / MIP model of the two critical ships
class Model:
    """min z ; z >= cost(ship k) ; mean gain(ship 0) + mean loss(ship 11) >= NEED ; flow conservation ; one factor-1 and one factor-10 visit
    per node (a 10x visit needs an earlier 1x visit) ; hop limits ; subtour cuts.
    rows: 0,1 z | 2 mean | 3,4 hops | 5,6 start | flow0 N | flow1 N | cap N | capW0 N | capW N | cuts"""
    def __init__(s, need=NEED):
        h = s.h = highspy.Highs(); h.setOptionValue("output_flag", False)
        s.F = [7, 7 + N]; s.C = 7 + 2 * N; s.W0 = 7 + 3 * N; s.W = 7 + 4 * N; nr = s.nr = 7 + 5 * N
        lo = np.zeros(nr); up = np.zeros(nr)
        up[0:2] = inf; lo[2] = need; up[2] = inf; lo[3:5] = -inf; up[3:5] = JUMPS; lo[5:7] = 1; up[5:7] = 1
        for k in (0, 1): lo[s.F[k] + D] = 1; up[s.F[k] + D] = 1
        lo[s.C:] = -inf; up[s.C:s.C + N] = 1; up[s.W0:] = 0; s.lo = lo; s.up = up
        h.addRows(nr, lo, up, 0, np.zeros(nr, np.int32), np.zeros(0, np.int32), np.zeros(0))
        h.addCol(1.0, 0, inf, 2, np.array([0, 1], np.int32), np.ones(2))
        s.ka = [-1]; s.wa = [0]; s.ea = [-1]; s.so = [(-1, -1)]
        for k in (0, 1):
            for o in ORG[SH[k]]:
                h.addCol(0.0, 0, inf, 2, np.array([5 + k, s.F[k] + o], np.int32), np.ones(2))
                s.ka.append(-1); s.wa.append(0); s.ea.append(-1); s.so.append((k, int(o)))
        s.ka = np.array(s.ka); s.wa = np.array(s.wa); s.ea = np.array(s.ea)
        s.isin = np.zeros((2, 2, NE), bool); s.cuts = []; s.cutkeys = set()
    def add(s, k, w, e):
        e = np.asarray(e, dtype=np.int64); e = e[okE[e] & ~s.isin[k, w][e]]; s.isin[k, w][e] = True; n = len(e)
        if n == 0: return 0
        f = 10.0 if w else 1.0; one = np.ones(n); a = src[e]
        R = [np.full(n, k), np.full(n, 2), np.full(n, 3 + k), s.F[k] + a, s.F[k] + dst[e]]; V = [-v[e] * f, m[e] * SG[k], one, -one, one]
        if not w:
            R += [s.C + a, s.W + a]; V += [one, -one]
            if k == 0: R.append(s.W0 + a); V.append(-one)
        else:
            R.append(s.W + a); V.append(one)
            if k == 0: R.append(s.W0 + a); V.append(one)
        for i, (kk, S, u) in enumerate(s.cuts):
            if kk == k: R.append(np.full(n, s.nr + i)); V.append(((~S[a]) & S[dst[e]]).astype(float) - (a == u) * (0.0 if w else 1.0))
        R = np.array(R).T; V = np.array(V).T; nz = V != 0; cnt = nz.sum(1); st = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)
        s.h.addCols(n, np.zeros(n), np.zeros(n), np.full(n, inf), int(cnt.sum()), st, R[nz].astype(np.int32), V[nz])
        s.ka = np.concatenate([s.ka, np.full(n, k)]); s.wa = np.concatenate([s.wa, np.full(n, w)]); s.ea = np.concatenate([s.ea, e]); return n
    def add_cut(s, k, S, u):
        """subtour elimination: flow of ship k into S (incl. starts in S) >= first-visit flow through u, u in S"""
        key = (k, u, np.nonzero(S)[0].tobytes())
        if key in s.cutkeys: return 0
        s.cutkeys.add(key); s.cuts.append((k, S, u)); e = np.maximum(s.ea, 0)
        c = np.where(s.ka == k, ((~S[src[e]]) & S[dst[e]]).astype(float) - ((src[e] == u) & (s.wa == 0)), 0.0)
        for j, (kk, o) in enumerate(s.so):
            if kk == k and S[o]: c[j] = 1.0
        i = np.nonzero(c)[0]; s.h.addRow(0.0, inf, len(i), i.astype(np.int32), c[i]); return 1
    def solve(s):
        s.h.run(); sol = s.h.getSolution(); s.x = np.array(sol.col_value); s.y = np.array(sol.row_dual); s.obj = s.h.getInfo().objective_function_value; return s.obj
    def rc(s, k, w, y):
        f = 10.0 if w else 1.0
        r = v * f * y[k] - m * SG[k] * y[2] - y[3 + k] + y[s.F[k] + src] - y[s.F[k] + dst]
        if not w:
            r = r - y[s.C + src] + y[s.W + src]
            if k == 0: r += y[s.W0 + src]
        else:
            r = r - y[s.W + src]
            if k == 0: r -= y[s.W0 + src]
        for i, (kk, S, u) in enumerate(s.cuts):
            yi = y[s.nr + i] if s.nr + i < len(y) else 0.0
            if kk != k or abs(yi) < 1e-12: continue
            r[(~S[src]) & S[dst]] -= yi
            if not w: r[src == u] += yi
        r[~okE] = 1e9; return r
    def flows(s, k, x):
        i = np.where((s.ka[:len(x)] == k) & (x > 1e-7))[0]
        return s.ea[i], s.wa[i], x[i], {o: x[j] for j, (kk, o) in enumerate(s.so) if kk == k and x[j] > 1e-7}
    def separate(s, k, x, eps, maxcuts=80):
        """violated subtour cuts by max-flow from a super source to every visited node"""
        e, w, f, st = s.flows(k, x); SC = 10 ** 7
        nodes, inv = np.unique(np.concatenate([src[e], dst[e], np.array(list(st), dtype=np.int64)]), return_inverse=True)
        n = len(nodes); ne = len(e)
        rr = np.concatenate([inv[:ne], np.full(len(st), n)]); cc = np.concatenate([inv[ne:2 * ne], inv[2 * ne:]]); ff = np.concatenate([f, list(st.values())])
        G = csr_matrix((np.round(ff * SC).astype(np.int32), (rr, cc)), shape=(n + 1, n + 1)); G.sum_duplicates()
        n1 = np.zeros(n + 1); np.add.at(n1, inv[:ne], f * (w == 0)); out = []; done = np.zeros(n + 1, bool)
        for u in np.argsort(-n1):
            if n1[u] < eps or len(out) >= maxcuts: break
            if done[u] or nodes[u] == D: continue
            r = maximum_flow(G, n, int(u))
            if r.flow_value < (n1[u] - eps) * SC:
                res = (G - r.flow).tocsr(); res.data = (res.data > 0).astype(np.int32); res.eliminate_zeros()
                bb = breadth_first_order(res.T.tocsr(), int(u), return_predecessors=False); bb = bb[bb < n]
                S = np.zeros(N, bool); S[nodes[bb]] = True; b = bb[np.argmax(n1[bb])]
                out.append((S, int(nodes[b]))); done[bb] = True
        return out

ordD = np.argsort(dst, kind="stable"); stD = np.searchsorted(dst[ordD], np.arange(1, N)); sS = src[ordD]
def smooth_duals(L, k):
    """Re-optimise the potentials of nodes without flow of ship k by Bellman-Ford over ALL edges.
    Returns improving columns (incl. the predecessor chains needed to use them) and the new potentials."""
    y0 = L.y.copy(); p = y0[L.F[k]:L.F[k] + N].copy(); y0[L.F[k]:L.F[k] + N] = 0
    cb = np.minimum(L.rc(k, 0, y0), L.rc(k, 1, y0)); e, w, f, st = L.flows(k, L.x)
    fixed = np.zeros(N, bool); fixed[src[e]] = True; fixed[dst[e]] = True; fixed[D] = True; fixed[list(st)] = True
    q = np.where(fixed, p, 1e6)
    for o in ORG[SH[k]]:
        if not fixed[o]: q[o] = -y0[5 + k] - sum(y0[L.nr + i] for i, (kk, S, u) in enumerate(L.cuts) if kk == k and S[o])
    cs = cb[ordD]; free = ~fixed; free[0] = False
    for _ in range(60):
        cand = np.minimum.reduceat(cs + q[sS], stD); new = q.copy(); new[1:] = np.where(free[1:], np.minimum(q[1:], cand), q[1:])
        ch = np.abs(new - q).max(); q = new
        if ch < 1e-10: break
    red = cb + q[src] - q[dst]; viol = np.where((red < -1e-6) & okE)[0]; add = set(viol.tolist()); stk = list({int(u) for u in src[viol] if free[u]}); seen = set(stk)
    while stk:
        u = stk.pop(); i = stD[u - 1]; j = stD[u] if u < N - 1 else NE; jj = i + int(np.argmin(cs[i:j] + q[sS[i:j]])); add.add(int(ordD[jj])); a = int(sS[jj])
        if free[a] and a not in seen: seen.add(a); stk.append(a)
    return np.array(sorted(add), dtype=np.int64), q, float(red[okE].min())

def certified_duals(L):
    """dual vector that is feasible w.r.t. EVERY edge column; returns (valid lower bound, duals)"""
    y = L.y.copy()
    for k in (0, 1): y[L.F[k]:L.F[k] + N] = smooth_duals(L, k)[1]
    y[L.F[0]] = y[L.F[1]] = 0
    viol = np.zeros(N)                                             # absorb residual infeasibility in the capacity duals
    for k in (0, 1):
        for w in (0, 1): r = L.rc(k, w, y); np.maximum.at(viol, src[okE], np.maximum(0, -r[okE]))
    y[L.W:L.W + N] = np.minimum(y[L.W:L.W + N], 0); y[L.W0:L.W0 + N] = np.minimum(y[L.W0:L.W0 + N], 0)
    y[L.C:L.C + N] = np.minimum(y[L.C:L.C + N], 0) - 2 * viol; y[L.W:L.W + N] -= viol
    for k in (0, 1):                                               # start columns
        s = max(y[5 + k] + y[L.F[k] + o] + sum(y[L.nr + i] for i, (kk, S, u) in enumerate(L.cuts) if kk == k and S[o]) for o in ORG[SH[k]]); y[5 + k] -= max(0, s)
    mu = y[0] + y[1]; assert mu <= 1 + 1e-9 and y[2] >= 0
    mn = min(float(L.rc(k, w, y)[okE].min()) for k in (0, 1) for w in (0, 1))
    lb = y[2] * NEED + JUMPS * min(0, y[3]) + JUMPS * min(0, y[4]) + y[5] + y[6] + y[L.F[0] + D] + y[L.F[1] + D] + y[L.C:L.C + N].sum()
    return lb, y, mn, float(viol.sum())

# ------------------------------------------------------------------ integer solution -> paths
def trails(L, k, x, limit=4000):
    """All Euler trails origin -> D of ship k's selected edges (None if the edge set is disconnected)."""
    e, w, f, st = L.flows(k, x); e = e[f > 0.5]; o = max(st, key=st.get); adj = {}
    for j in e: adj.setdefault(int(src[j]), []).append(int(dst[j]))
    tot = len(e); out = []
    def main_path():                                               # greedy trail (component of the origin only)
        a = {u: l[:] for u, l in adj.items()}; u = o; p = []
        while u != D: p.append(u); u = a[u].pop()
        return p
    sys.setrecursionlimit(10000)
    def rec(u, p, used):
        if len(out) >= limit: return
        pushed = 0
        while True:
            if u == D:
                if used == tot: out.append(p[:])
                break
            l = [b for b in adj[u] if (u, b) not in inuse]
            if not l: break
            if len(l) == 1 or len(set(l)) == 1:
                inuse.add((u, l[0])); hist.append((u, l[0])); p.append(u); pushed += 1; used += 1; u = l[0]; continue
            for b in set(l):
                inuse.add((u, b)); p.append(u); rec(b, p, used + 1); p.pop(); inuse.discard((u, b))
            break
        for _ in range(pushed): p.pop(); inuse.discard(hist.pop())
    inuse = set(); hist = []; rec(o, [], 0)
    return out, main_path()

def pair_cost(p0, p11):
    """exact penalised cost of the two critical ships (same rule as the UDP: visits ordered by time)"""
    vis = {}; E2 = []
    for k, p in ((0, p0), (1, p11)):
        t = delay[SH[k]] * 1e3
        for a, b in zip(p, p[1:] + [D]):
            j = eid[(a, b)]; vis.setdefault(a, []).append((t, k, len(E2))); E2.append((k, j)); t += m[j]
    c = [0.0, 0.0]
    for a, l in vis.items():
        for r, (_, k, i) in enumerate(sorted(l, key=lambda z: z[0])): c[k] += v[E2[i][1]] * 10.0 ** min(r, 10)
    return max(c), c

def realise(L, x):
    """best (p0, p11) realising an integer flow; connected flag tells whether all selected edges could be used"""
    t0, g0 = trails(L, 0, x); t1, g1 = trails(L, 1, x); conn = bool(t0) and bool(t1)
    c0 = min(t0, key=lambda p: pair_cost(p, (t1 or [g1])[0])[1][0]) if t0 else g0
    c1 = min(t1, key=lambda p: pair_cost(c0, p)[0]) if t1 else g1
    return c0, c1, conn

# ------------------------------------------------------------------ arc filter
def path_filter(rcs, starts, gap):
    """keep the columns that lie on some origin -> D walk of total reduced cost <= gap. All reduced costs are >= 0, so a pair of
    paths using any other column costs more than LB + gap."""
    out = {}
    for k in (0, 1):
        E_ = [np.where(rcs[k, w] <= gap)[0] for w in (0, 1)]; e = np.concatenate(E_); w = np.concatenate([np.full(len(a), i) for i, a in enumerate(E_)])
        r = np.maximum(0, np.concatenate([rcs[k, i][a] for i, a in enumerate(E_)])); o = np.lexsort((r, e)); u = o[np.concatenate([[True], e[o][1:] != e[o][:-1]])]
        back = dijkstra(csr_matrix((r[u] + 1e-12, (dst[e[u]], src[e[u]])), shape=(N, N)), indices=D)
        fwd = dijkstra(csr_matrix((np.concatenate([r[u] + 1e-12, [c + 1e-12 for c, _ in starts[k]]]), (np.concatenate([src[e[u]], [0] * len(starts[k])]),
                       np.concatenate([dst[e[u]], [a for _, a in starts[k]]]))), shape=(N, N)), indices=0)
        keep = fwd[src[e]] + r + back[dst[e]] <= gap
        for i in (0, 1): out[k, i] = e[keep & (w == i)]
    return out

# ------------------------------------------------------------------ exact single-ship solver (used for polishing)
class ShipSolver:
    """one critical ship alone: mode 'c' = min variance s.t. mean gain >= val ; mode 'm' = max mean gain s.t. variance <= val; banned nodes excluded"""
    def __init__(s, k, cols, cuts):
        s.k = k; M = s.M = Model()
        for w in (0, 1): M.add(k, w, cols[k, w])
        h = s.h = M.h; n = s.n = len(M.ka); o = 1 - k; s.e = np.maximum(M.ea, 0); s.real = M.ea >= 0
        for r in (o, 5 + o, M.F[o] + D): h.changeRowBounds(r, -inf, inf)
        h.changeColsIntegrality(n - 1, np.arange(1, n, dtype=np.int32), np.array([highspy.HighsVarType.kInteger] * (n - 1)))
        h.setOptionValue("threads", 1); h.setOptionValue("mip_abs_gap", 1e-5); s.pool = []
        h.setCallback(lambda ct, msg, do, di, ud: s.pool.append(np.array(do.mip_solution)), None); h.startCallback(highspy.cb.HighsCallbackType.kCallbackMipImprovingSolution)
        pres = set(zip(src[s.e[s.real]].tolist(), dst[s.e[s.real]].tolist())); s.keys = set()
        for c in cuts:
            if c[0] == k: s.add(c, pres)
    def add(s, c, pres=None):
        k, S, u = c; S = np.asarray(S); key = (u, S.tobytes())
        if key in s.keys: return
        s.keys.add(key)
        if pres is not None and len(S) <= 3 and sum(1 for a in S for b in S if (a, b) in pres) < len(S): return
        z = np.zeros(N, bool); z[S] = True; s.M.add_cut(k, z, u)
    def solve(s, mode, val, banned, tl=30):
        k = s.k; h = s.h; n = s.n; ub = np.ones(n); b = np.zeros(N, bool); b[banned] = True
        ub[s.real & (b[src[s.e]] | b[dst[s.e]])] = 0
        for j, (kk, o) in enumerate(s.M.so):
            if kk == 1 - k: ub[j] = 0
        h.changeColsBounds(n - 1, np.arange(1, n, dtype=np.int32), np.zeros(n - 1), ub[1:])
        if mode == "c": c = np.zeros(n); c[0] = 1; h.changeRowBounds(2, val, inf); h.changeColBounds(0, 0, inf)
        else: h.changeRowBounds(2, -inf, inf); h.changeColBounds(0, 0, val); c = np.where(s.real, -m[s.e] * SG[k], 0.0)
        h.changeColsCost(n, np.arange(n, dtype=np.int32), c); best = None
        for r in range(30):
            s.pool.clear(); h.setOptionValue("time_limit", float(tl)); h.run()
            if h.getInfo().primal_solution_status == 2: s.pool.append(np.array(h.getSolution().col_value))
            if not s.pool: return None
            new = 0; C = []
            for q in s.pool:
                C = s.M.separate(k, q, 0.5)
                for S, u in C: s.add((k, np.nonzero(S)[0], u)); new += 1
                if not C:
                    t = trails(s.M, k, q)[0]
                    if t: best = min(t, key=lambda p: pair_cost(p, [int(ORG[11][0])])[1][0] if k == 0 else pair_cost([int(ORG[0][0])], p)[1][1])
            if not C or new == 0: return best
        return best

def ship_cost(p, k): return pair_cost(p, [int(ORG[11][0])])[1][0] if k == 0 else pair_cost([int(ORG[0][0])], p)[1][1]
def ship_mean(p, k): return path_stats(p)[0] * SG[k]
def polish(SP, P, out, wid, deadline):
    """move time shift between the two ships with exact single-ship solves until no step improves max(variance)"""
    best = pair_cost(*P)[0]; step = 0.04; rng = np.random.default_rng(wid)
    while step > 0.002 and time.time() < deadline:
        Z = best - step; ok = False
        for a in ((0, 1) if rng.random() < .5 else (1, 0)):
            q = SP[a].solve("m", Z, P[1 - a])
            if q is None: continue
            r = SP[1 - a].solve("c", NEED - ship_mean(q, a), q)
            if r is None: continue
            pr = [None, None]; pr[a] = q; pr[1 - a] = r; z = pair_cost(*pr)[0]
            if path_stats(pr[0])[0] - path_stats(pr[1])[0] >= NEED: out.put((wid, "exact polishing", z, pr[0], pr[1]))
            if z < best - 1e-6 and path_stats(pr[0])[0] - path_stats(pr[1])[0] >= NEED: P = pr; best = z; ok = True; break
        if not ok: step /= 3
    return best, P

# ------------------------------------------------------------------ search process
def search_process(wid, cols, cuts, ub0, deadline, out, seed, tmp):
    highspy.Highs.resetGlobalScheduler(True)         # the forked child must not reuse the parent's HiGHS thread pool
    rng = np.random.default_rng(1000 * seed + wid); M = Model(); present = [set(), set()]
    for (k, w), e in cols.items(): M.add(k, w, e); present[k] |= set(zip(src[e].tolist(), dst[e].tolist()))
    def put(c):
        k, S, u = c; S = np.asarray(S)
        if len(S) <= 3:
            q = set(S.tolist())
            if sum(1 for a in q for b in q if (a, b) in present[k]) < len(q): return 0
        z = np.zeros(N, bool); z[S] = True; return M.add_cut(k, z, u)
    for c in cuts: put(c)
    h = M.h; n = len(M.ka); idx = np.arange(1, n, dtype=np.int32); ncut0 = len(M.cuts)
    h.changeColsBounds(n - 1, idx, np.zeros(n - 1), np.ones(n - 1)); h.changeColsIntegrality(n - 1, idx, np.array([highspy.HighsVarType.kInteger] * (n - 1)))
    h.setOptionValue("threads", 1); h.setOptionValue("mip_rel_gap", 0.0); h.setOptionValue("mip_abs_gap", 1e-4)
    col = {(int(k), int(e)): j for j, (k, w, e) in enumerate(zip(M.ka, M.wa, M.ea)) if e >= 0 and w == 0}; scol = {so: j for j, so in enumerate(M.so)}
    ar = M.ea[M.ea >= 0]; adj = {}
    for a, b in zip(src[ar].tolist(), dst[ar].tolist()): adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    pool = []; stop = [np.inf, np.inf]
    def cb(ct, msg, do, di, ud):
        if ct == highspy.cb.HighsCallbackType.kCallbackMipImprovingSolution: pool.append(np.array(do.mip_solution)); stop[0] = min(stop[0], time.time() + stop[1])
        elif ct == highspy.cb.HighsCallbackType.kCallbackMipInterrupt: di.user_interrupt = bool(time.time() > stop[0])
    h.setCallback(cb, None); h.startCallback(highspy.cb.HighsCallbackType.kCallbackMipImprovingSolution); h.startCallback(highspy.cb.HighsCallbackType.kCallbackMipInterrupt)
    def run(tl, grace):
        pool.clear(); stop[0] = np.inf; stop[1] = grace; h.setOptionValue("time_limit", max(1.0, min(tl, deadline - time.time()))); h.run()
        if h.getInfo().primal_solution_status == 2: pool.append(np.array(h.getSolution().col_value))
        st = h.modelStatusToString(h.getModelStatus())
        if st in ("Not Set", "Load error", "Model error", "Presolve error", "Solve error", "Postsolve error"):
            out.put((wid, "info", f"HiGHS returned '{st}'")); time.sleep(1.0)
        return st
    def harvest(tag):
        """add violated subtour cuts of all incumbents; report connected pairs; return (new cuts, best pair, connected single paths, loops of last)"""
        nw = 0; best = (np.inf, None); half = []; last = 0
        for q in pool:
            V = [M.separate(k, q, 0.5) for k in (0, 1)]; last = len(V[0]) + len(V[1])
            for k in (0, 1):
                for S, u in V[k]: nw += M.add_cut(k, S, u)
            if last == 0:
                p0, p1, conn = realise(M, q)
                if conn:
                    z = pair_cost(p0, p1)[0]; out.put((wid, tag, z, p0, p1))
                    if z < best[0] and path_stats(p0)[0] - path_stats(p1)[0] >= NEED: best = (z, [p0, p1])
            else:
                for k in (0, 1):
                    t, main_path = trails(M, k, q)
                    if not V[k] and t: half.append((float(q[0]), k, t[0]))
                    else: half.append((float(q[0]) + 5.0, k, main_path))     # fallback: keep the loop-free main path of this ship
        return nw, best, half, last
    def sub(fix, ub, tl, tag):
        """solve the two-ship problem to optimality with the columns `fix` forced into the solution"""
        lb = np.zeros(n); lb[fix] = 1; h.changeColsBounds(n - 1, idx, lb[1:], np.ones(n - 1)); t = time.time(); best = (ub, None)
        while True:
            h.changeColBounds(0, 0, best[0]); st = run(tl - (time.time() - t), np.inf); nw, b, _, last = harvest(tag)
            if b[1] and b[0] < best[0]: best = b
            if not pool or (last == 0 and st == "Optimal") or time.time() - t > tl or time.time() > deadline: return best, time.time() - t
    def columns_of(P): return np.array([j for k in (0, 1) for j in [scol.get((k, P[k][0]), -1)] + [col.get((k, eid[(a, b)]), -1) for a, b in zip(P[k], P[k][1:] + [D])]])
    def share(cur):
        f = f"{tmp}/w{wid}.pkl"; pickle.dump((cur, [(k, np.nonzero(S)[0], u) for k, S, u in M.cuts[ncut0:]]), open(f + ".t", "wb")); os.replace(f + ".t", f); b = cur
        for g in glob.glob(f"{tmp}/w*.pkl"):
            if g == f: continue
            try: o, C = pickle.load(open(g, "rb"))
            except Exception: continue
            for c in C: put(c)
            if o[0] < b[0] - 0.02: b = o
        return b
    SP = None; polished = set()
    cur = (ub0, None); best = cur; free = 380.0; it = 0; tabu = set()
    while time.time() < deadline:
        it += 1; new = None
        if cur[1] is None or (wid == 1 and rng.random() < 0.12):
            # ---- joint branch-and-cut burst
            h.changeColsBounds(n - 1, idx, np.zeros(n - 1), np.ones(n - 1)); h.changeColBounds(0, 0, best[0] - 1e-4); h.setOptionValue("random_seed", int(rng.integers(1, 10 ** 6)))
            t = time.time(); st = run(150, 3.0); nw, b, half, last = harvest("joint branch-and-cut"); new = b if b[1] else None
            out.put((wid, "info", f"joint burst {time.time()-t:.0f}s {st}: incumbents {[round(float(q[0]), 3) for q in pool[-3:]]}, loops in last {last}, cuts {len(M.cuts)}"))
            seen = set()
            for z, k, p in sorted(half, key=lambda a: a[0])[:3]:
                if tuple(p) in seen or tuple(p) in tabu: continue
                seen.add(tuple(p)); tabu.add(tuple(p)); J = [scol[(k, p[0])]] + [col[(k, eid[(a, b_)])] for a, b_ in zip(p, p[1:] + [D]) if (k, eid[(a, b_)]) in col]
                b, dt = sub(np.array(J), best[0] - 1e-4 if best[1] else ub0 + 3.0, 60, f"exact repair of ship {SH[1-k]}")
                out.put((wid, "info", f"repair from z={z:.4f} (ship {SH[k]} kept): {'z=%.5f' % b[0] if b[1] else 'nothing better'} in {dt:.1f}s"))
                if b[1] and (new is None or b[0] < new[0]): new = b
            if new and (cur[1] is None or new[0] < cur[0]): cur = new
        else:
            # ---- exact large-neighbourhood step
            J = columns_of(cur[1]); keep = np.ones(len(J), bool); mode = int(rng.integers(3)); tgt = int(min(0.96 * len(J), free * (0.8 + 0.4 * rng.random())))
            if mode == 0: keep[rng.choice(len(J), tgt, replace=False)] = False
            elif mode == 1:
                while (~keep).sum() < tgt: a = rng.integers(len(J)); keep[a:a + rng.integers(5, 30)] = False
            else:
                nodes = np.array([int(src[M.ea[j]]) if j >= 0 and M.ea[j] >= 0 else 0 for j in J]); pos = {}
                for i, a in enumerate(nodes): pos.setdefault(int(a), []).append(i)
                fr = [int(rng.choice(nodes[nodes > 0]))]; seen = set(fr)
                while fr and (~keep).sum() < tgt:
                    a = fr.pop(rng.integers(len(fr)))
                    for i in pos.get(a, []): keep[max(0, i - 1):i + 1] = False
                    nb = [b for b in adj.get(a, ()) if b not in seen]; rng.shuffle(nb); nb = [b for b in nb if b in pos][:4] + nb[:1]; seen |= set(nb); fr += nb
            b, dt = sub(J[keep & (J >= 0)], cur[0] + (0.0 if rng.random() < 0.85 else 0.02) - 1e-4, 25, "exact LNS " + ("random", "segments", "cluster")[mode])
            if dt > 18: free = max(30, free * 0.93)
            elif dt < 8: free = min(0.96 * len(J), free * 1.06)
            if b[1]: cur = b
        if cur[1] and tuple(map(tuple, cur[1])) not in polished:
            if SP is None: SP = [ShipSolver(k, cols, cuts + [(k_, np.nonzero(S)[0], u) for k_, S, u in M.cuts[ncut0:]]) for k in (0, 1)]
            polished.add(tuple(map(tuple, cur[1]))); t = time.time(); z, P = polish(SP, [list(cur[1][0]), list(cur[1][1])], out, wid, deadline)
            out.put((wid, "info", f"polishing {cur[0]:.5f} -> {z:.5f} in {time.time()-t:.0f}s"))
            if z < cur[0]: cur = (z, P); polished.add(tuple(map(tuple, P)))
        if cur[1] and cur[0] < best[0] - 1e-9: best = cur; share(best)
        if it % 10 == 0 or cur[1] is None:
            b = share(best)
            if b[1] and b[0] < cur[0] - 0.02: cur = b; best = min(best, b, key=lambda a: a[0])
            out.put((wid, "info", f"iteration {it}: current {cur[0]:.5f}, best {best[0]:.5f}, free arcs {free:.0f}, cuts {len(M.cuts)}"))
    out.put((wid, "done", ""))

# ================================================================== main
def main():
    log(f"critical pair: ships 0 and 11, required joint shift {NEED/1e3:.7f}"); others = None; deadline = T_START + args.time
    # ---- 0. heuristic baseline
    for share in (0.5, 0.51):
        forb = np.zeros(N, bool); c0, p0 = dp_route(0, NEED * share + 1e-3, 1e9, forb, lams=(0.6, 0.7))
        if p0 is None: continue
        forb[p0] = True; c1, p1 = dp_route(11, -1e9, -(NEED - path_stats(p0)[0]) - 1e-3, forb, lams=(0.6, 0.7))
        if p1 is None: continue
        sol = fill_others(p0, p1, others)
        if sol: others = sol; evaluate(sol, f"DP heuristic, split {share}")
    # ---- 1. LP by column generation
    L = Model(); lam = 0.61; L.h.setOptionValue("solver", "ipm")
    for k in (0, 1):
        c = v - lam * m * SG[k]; L.add(k, 0, np.where((c < 0.8) & (v < 4))[0]); L.add(k, 1, np.where(v < 0.15)[0])
        a = np.where(np.isin(src, ORG[SH[k]]))[0]; L.add(k, 0, a[np.argsort(c[a])[:1500]])
        a = np.where(dst == D)[0]; L.add(k, 0, a[np.argsort(c[a])[:400]])
    def price():
        A = [smooth_duals(L, k) for k in (0, 1)]; tot = 0
        for k in (0, 1):
            y = L.y.copy(); y[L.F[k]:L.F[k] + N] = A[k][1]
            add1 = np.where(L.rc(k, 1, y) < -1e-6)[0]; near = np.where(L.rc(k, 0, y) < 0.25)[0]
            tot += L.add(k, 0, A[k][0]) + L.add(k, 1, add1); L.add(k, 0, near[:20000])
        return tot
    for it in range(40):
        o = L.solve(); tot = price(); log(f"LP pricing round {it}: objective {o:.4f}, improving columns {tot}, columns {len(L.ka)}")
        if tot == 0: break
    # ---- 2. subtour cuts at the root
    L.h.setOptionValue("solver", "simplex")
    for it in range(500):
        nc = sum(L.add_cut(k, S, u) for k in (0, 1) for S, u in L.separate(k, L.x, 0.02)); o = L.solve(); tot = 0
        if nc == 0 or it % 5 == 4: tot = price()
        if tot: o = L.solve()
        log(f"root cut round {it}: bound {o:.5f}, new cuts {nc}, total {len(L.cuts)}, priced {tot}")
        if nc == 0 and tot == 0: break
    LB, Y, mn, vs = certified_duals(L)
    log(f"certified lower bound for the complete problem: {LB:.5f} (LP {L.obj:.5f}, min reduced cost over all {4*NE} columns {mn:.1e}, absorbed {vs:.1e})")
    # ---- 3. arc filter and short-cycle cuts
    RC = {(k, w): L.rc(k, w, Y) for k in (0, 1) for w in (0, 1)}
    starts = [[(max(0.0, -Y[5 + k] - Y[L.F[k] + o] - sum(Y[L.nr + i] for i, (kk, S, u) in enumerate(L.cuts) if kk == k and S[o])), int(o)) for o in ORG[SH[k]]] for k in (0, 1)]
    cols = path_filter(RC, starts, args.gap); cuts = [(k, np.nonzero(S)[0], u) for k, S, u in L.cuts]
    for k in (0, 1):
        A = {}
        for a, b in zip(src[cols[k, 0]].tolist(), dst[cols[k, 0]].tolist()): A.setdefault(a, set()).add(b)
        cyc = {frozenset((a, b)) for a in A for b in A[a] if a in A.get(b, ())} | {frozenset((a, b, c)) for a in A for b in A[a] for c in A.get(b, ()) if c != a and a in A.get(c, ())}
        cuts += [(k, np.array(sorted(c)), u) for c in sorted(map(sorted, cyc)) for u in c]
    if args.cut_pool:
        pool_ = pickle.load(open(args.cut_pool, "rb")); cuts += pool_; log(f"loaded {len(pool_)} subtour cuts from {args.cut_pool}")
    log(f"arc filter {args.gap}: columns {[(key, len(a)) for key, a in cols.items()]}, initial subtour cuts {len(cuts)}")
    pickle.dump(dict(LB=LB, Y=Y, cols=cols, cuts=cuts, gap=args.gap, rc={key: RC[key][a] for key, a in cols.items()}), open(f"{OUT}/root.pkl", "wb"))
    # ---- 4./5. parallel exact search; complete and evaluate every connected pair
    tmp = f"{OUT}/tmp"; os.makedirs(tmp, exist_ok=True); [os.remove(f) for f in glob.glob(tmp + "/*")]
    ctx = mp.get_context("fork"); Q = ctx.Queue(); W = [ctx.Process(target=search_process, args=(w, cols, cuts, LB + 1.5 * args.gap, deadline, Q, args.seed, tmp), daemon=True) for w in (0, 1)]
    for w in W: w.start()
    alive = 2; seen = set()
    while alive:
        try: r = Q.get(timeout=120)
        except queue.Empty:
            if time.time() > deadline + 60: break
            continue
        if r[1] == "done": alive -= 1; continue
        if r[1] == "info": log(f"   worker {r[0]}: {r[2]}"); continue
        _, tag, z, p0, p1 = r; key = (tuple(p0), tuple(p1))
        if key in seen: continue
        seen.add(key); sol = fill_others(p0, p1, others)
        if sol is None: log("could not route the other ships"); continue
        others = sol; fit, ok = evaluate(sol, tag)
        if abs(fit - z) > 1e-6: log(f"   note: official score {fit:.6f} differs from the pair cost {z:.6f}")
    for w in W: w.terminate()
    # ---- report
    best = evaluate.best_paths; x = np.load(f"{OUT}/best_chromosome.npy"); final = list(UDP.fitness(x))
    json.dump([{"decisionVector": x.tolist(), "problem": "wormhole-transportation-network", "challenge": "spoc-2-wormhole-transportation-network",
                "name": "", "description": ""}], open(f"{OUT}/best_solution.json", "w"))
    cost = UDP._accumulate_variances([np.append(p, D) for p in best]) * 1e4; gaps, arr = UDP._compute_arrival_gaps([np.append(p, D) for p in best])
    json.dump(dict(score=float(final[0]), origin_violations=int(final[1]), path_violations=int(final[2]), window_constraint=float(final[3]), root_lower_bound=float(LB),
                   evaluations=evaluate.n, optimisation_wall_s=el(), cost_per_ship=cost.tolist(), arrival_times=arr.tolist(), hops=[len(p) for p in best]), open(f"{OUT}/summary.json", "w"), indent=1)
    log("FINAL", final, "root lower bound", LB, "evaluations", evaluate.n); log("cost per ship", np.round(cost, 3).tolist())
if __name__ == "__main__":
    main()
