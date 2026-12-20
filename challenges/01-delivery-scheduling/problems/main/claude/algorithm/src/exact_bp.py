"""Branch-and-price for a fixed station order with movable windows.

Question answered for a target Z: is there a feasible integer schedule (this order, window cuts within
+-R ms of a reference) in which every station gets at least Z of A, B and C?
Master LP : max number of stations covered by single-station loads (columns) s.t. every asteroid used
            at most once and consecutive windows separated by > 1 day.
Pricing   : first the column pool, then an exact knapsack-type enumeration (src/pricer.cpp).
Bounding  : Lagrangian bound < 12  => the node cannot contain a solution at target Z.
"""
import sys, time, argparse, ctypes, os
import numpy as np, highspy
from scipy.sparse import csr_matrix, vstack
G = 1001; NST = 12; NAST = 340
HERE = os.path.dirname(os.path.abspath(__file__))

class Pricer:
    def __init__(self, lib, opps):
        self.L = ctypes.CDLL(lib); assert self.L.load_opps(opps.encode()) > 0
        self.buf = np.zeros(400000, np.int32); self.oc = np.zeros(20000)
    def __call__(self, s, Z, y, status, lo, hi, thr, maxo, maxn=30_000_000):
        P = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t)); I, D = ctypes.c_int, ctypes.c_double
        y = np.ascontiguousarray(y, float); status = np.ascontiguousarray(status, np.int32)
        lt = np.array([q[0] for q in lo], np.int32); lc = np.array([q[1] for q in lo], float); ht = np.array([q[0] for q in hi], np.int32); hc = np.array([q[1] for q in hi], float)
        nn = ctypes.c_long(); lb = D(); tr = I()
        n = self.L.price(I(s), I(Z), P(y, D), P(status, I), I(len(lt)), P(lt, I), P(lc, D), I(len(ht)), P(ht, I), P(hc, D), D(thr), I(maxo), ctypes.c_long(maxn), P(self.buf, I), I(len(self.buf)), P(self.oc, D), ctypes.byref(nn), ctypes.byref(lb), ctypes.byref(tr))
        res = []; p = 0
        for i in range(n):
            q = p
            while self.buf[p] >= 0: p += 1
            res.append((self.oc[i], tuple(sorted(self.buf[q:p].tolist())))); p += 1
        return res, lb.value, bool(tr.value), nn.value

def assignment_duals(O, order, cuts):
    """duals of the plain assignment LP for fixed windows: asteroid prices p_a and mass prices lam[s,j]"""
    cut = np.array([-G] + list(cuts) + [80000]); pos = {s: i for i, s in enumerate(order)}; P = np.array([pos[s] for s in O[:, 1]])
    I = np.where((O[:, 3] >= cut[P] + G) & (O[:, 3] <= cut[P + 1]))[0]; n = len(I); r = []; c = []; d = []
    for j in range(3): r.append((O[I, 1] - 1) * 3 + j); c.append(np.arange(n)); d.append(-O[I, 4 + j] * 1e-6)
    r.append(36 + O[I, 0] - 1); c.append(np.arange(n)); d.append(np.ones(n)); r.append(np.arange(36)); c.append(np.full(36, n)); d.append(np.ones(36))
    from scipy.optimize import linprog
    A = csr_matrix((np.concatenate(d), (np.concatenate(r), np.concatenate(c))), shape=(376, n + 1))
    R = linprog(np.r_[np.zeros(n), -1], A_ub=A, b_ub=np.r_[np.zeros(36), np.ones(340)], method='highs'); y = -R.ineqlin.marginals
    return -R.fun, np.r_[0, y[36:]], y[:36].reshape(12, 3)

class BP:
    def __init__(self, opps, lib, order, cuts, R, files, Z, seed=0, rnd=0.0, kappa=0.0, exbud=0.045):
        self.O = np.loadtxt(opps, skiprows=1).astype(np.int64); self.pr = Pricer(lib, opps); self.order = order; self.Z = round(Z * 1e6)
        self.pos = {s: i for i, s in enumerate(order)}; self.cuts = cuts; self.R = R; O = self.O
        self.rng = np.random.default_rng(seed); self.rnd = rnd; self.nodes = 0; self.exact_calls = 0; self.lps = 0; self.tlp = 0.0; self.per = 25; self.maxact = int(os.environ.get('MAXACT', 6000)); self.per = int(os.environ.get('PER', 25)); self.maxr = 6; self.s1 = int(os.environ.get('S1', 1)); self.s2 = int(os.environ.get('S2', 4))
        # tie-break: objective of a load is 1 - kappa * ex, ex = dual value consumed beyond the ideal amount
        self.kappa = kappa; zlp, self.p, lam = assignment_duals(O, order, cuts); self.base = np.r_[0, lam.sum(1) * Z]; self.cst = np.zeros(0); self.T0 = np.zeros(0, int); self.T1 = np.zeros(0, int); self.target = NST - kappa * exbud
        # allowed arrival range per station, boundary rows
        self.lo = {}; self.hi = {}
        for i, s in enumerate(order):
            self.lo[s] = 0 if i == 0 else cuts[i - 1] + G - R; self.hi[s] = 80000 if i == 11 else cuts[i] + R
        self.evt = [np.append(np.unique(O[O[:, 1] == order[i], 3]), 10**6) for i in range(11)]; self.wn = 0
        self.rows = []; self.tau = []; m = NST + NAST
        for i in range(11):
            s, t = order[i], order[i + 1]
            ts = np.unique(O[(O[:, 1] == s) & (O[:, 3] <= self.hi[s]) & (O[:, 3] >= cuts[i] - R), 3]); tt = np.unique(O[(O[:, 1] == t) & (O[:, 3] >= self.lo[t]), 3])
            keep = []; last = 0
            for x in ts:
                k = np.searchsorted(tt, x + G)  # number of early arrivals
                if k > last: keep.append(int(x)); last = k
            self.tau.append((np.array(keep, dtype=np.int64), m)); m += len(keep)
        self.m = m; self.key = set(); self.ids = []; self.st = np.zeros(0, int); self.val = np.zeros(0, int); self.Mem = np.zeros((0, NAST + 1), bool); self.At = csr_matrix((0, m))
        cand = []
        for f in files:
            for l in open(f):
                q = l.split(); cand.append(tuple(sorted(map(int, q[4:]))))
        self.append(cand)
        h = self.h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('threads', 1); h.setOptionValue('presolve', 'off')
        for _ in range(m): h.addRow(-1e30, 1.0, 0, np.array([], dtype=np.int32), np.array([]))
        h.changeObjectiveSense(highspy.ObjSense.kMaximize); self.act = np.zeros(0, np.int64); self.isact = np.zeros(len(self.ids), bool)
    def append(self, cand):
        """add loads (tuples of opportunity row ids) to the pool; returns indices"""
        O = self.O; new = []
        for t in cand:
            if t not in self.key: self.key.add(t); new.append(t)
        if not new: return np.zeros(0, np.int64)
        ln = np.array([len(t) for t in new]); fl = np.concatenate([np.array(t) for t in new]); ptr = np.r_[0, np.cumsum(ln)]
        v = np.minimum.reduce([np.add.reduceat(O[fl, j], ptr[:-1]) for j in (4, 5, 6)]); t0 = np.minimum.reduceat(O[fl, 3], ptr[:-1]); t1 = np.maximum.reduceat(O[fl, 3], ptr[:-1]); s = O[fl[ptr[:-1]], 1]
        L = np.array([0] + [self.lo[q] for q in range(1, 13)]); H = np.array([0] + [self.hi[q] for q in range(1, 13)]); P = np.array([0] + [self.pos[q] for q in range(1, 13)])
        ok = (v >= self.Z) & (t0 >= L[s]) & (t1 <= H[s]); k = np.where(ok)[0]
        if not len(k): return np.zeros(0, np.int64)
        rows = [s[k] - 1]; cols = [np.arange(len(k))]; loc = np.full(len(new), -1); loc[k] = np.arange(len(k)); own = np.repeat(np.arange(len(new)), ln); m = ok[own]
        rows.append(NST + O[fl[m], 0] - 1); cols.append(loc[own[m]]); M = np.zeros((len(k), NAST + 1), bool); M[loc[own[m]], O[fl[m], 0]] = True
        def rng(j, first, cnt):  # row ranges first .. first+cnt-1 for loads j
            if len(j) and cnt.sum(): e = np.repeat(np.cumsum(np.r_[0, cnt[:-1]]), cnt); rows.append(np.repeat(first, cnt) + np.arange(cnt.sum()) - e); cols.append(np.repeat(j, cnt))
        ps = P[s[k]]
        for i in range(12):
            j = np.where(ps == i)[0]
            if not len(j): continue
            if i < 11: T, b = self.tau[i]; c = np.searchsorted(T, t1[k[j]], side='right'); rng(j, np.full(len(j), b), c)
            if i > 0: T, b = self.tau[i - 1]; c = np.searchsorted(T, t0[k[j]] - G, side='right'); rng(j, b + c, len(T) - c)
        rows = np.concatenate(rows); cols = np.concatenate(cols); S = csr_matrix((np.ones(len(rows)), (cols, rows)), shape=(len(k), self.m)); n0 = len(self.ids); self.ids += [new[q] for q in k]
        self.At = vstack([self.At, S]).tocsr(); self.st = np.r_[self.st, s[k]]; self.T0 = np.r_[self.T0, t0[k]]; self.T1 = np.r_[self.T1, t1[k]]; self.val = np.r_[self.val, v[k]]; self.Mem = np.concatenate([self.Mem, M])
        self.cst = np.r_[self.cst, 1 - self.kappa * (M @ self.p - self.base[s[k]])]
        if hasattr(self, 'isact'): self.isact = np.r_[self.isact, np.zeros(len(k), bool)]
        return np.arange(n0, len(self.ids))
    def mask(self, dec, frm=0):
        st = self.st[frm:]; M = self.Mem[frm:]; ok = self.val[frm:] >= self.Z
        T0 = self.T0[frm:]; T1 = self.T1[frm:]
        for d in dec:
            if d[0] == 'W':
                _, i, tau, nx, side = d
                ok = ok & (~((st == self.order[i]) & (T1 > tau)) if side == 0 else ~((st == self.order[i + 1]) & (T0 < nx + G)))
                continue
            a, s, yes = d
            ok = ok & ((M[:, a] == (st == s)) if yes else ~(M[:, a] & (st == s)))
        return ok
    def add(self, J):
        S = self.At[J]; k = len(J)
        self.h.addCols(k, self.cst[J], np.zeros(k), np.ones(k), S.nnz, S.indptr[:-1].astype(np.int32), S.indices.astype(np.int32), S.data); self.act = np.concatenate([self.act, J]); self.isact[J] = True
    def cleanup(self):
        """drop columns with poor reduced cost from the LP (they stay in the pool)"""
        s = self.h.getSolution(); rc = self.cst[self.act] - self.At[self.act] @ np.maximum(np.array(s.row_dual), 0); x = np.array(s.col_value)
        bs = np.array([b == highspy.HighsBasisStatus.kBasic for b in self.h.getBasis().col_status]); sc = np.where(bs | (x > 1e-9), 10, rc); k = np.argsort(sc)
        kill = np.sort(k[:len(k) - self.maxact // 2]); kill = kill[~(bs | (x > 1e-9))[kill]]
        self.h.deleteCols(len(kill), kill.astype(np.int32)); self.isact[self.act[kill]] = False; self.act = np.delete(self.act, kill)
    def price_exact(self, y, dec, extra=0.0, maxo=40):
        self.exact_calls += 1; mxrc = np.zeros(NST); new = []; Lo = dict(self.lo); Hi = dict(self.hi)
        for d in dec:
            if d[0] == 'W':
                if d[4] == 0: Hi[self.order[d[1]]] = min(Hi[self.order[d[1]]], d[2])
                else: Lo[self.order[d[1] + 1]] = max(Lo[self.order[d[1] + 1]], d[3] + G)
        dec = [d for d in dec if d[0] != 'W']
        for i, s in enumerate(self.order):
            stat = np.zeros(NAST + 1, np.int32)
            for a, q, yes in dec:
                if yes: stat[a] = 1 if q == s else -1
                elif q == s and stat[a] == 0: stat[a] = -1
            hi = [(Hi[s], 0.0)]
            if i < 11:
                T, b = self.tau[i]; w = y[b:b + len(T)]; nz = [j for j in np.where(w > 1e-9)[0] if T[j] <= Hi[s]]; hi = []; c = 0.0
                for j in nz: hi.append((int(T[j]) - 1, c)); c += w[j]
                hi.append((Hi[s], c))
            lo = [(Lo[s], 0.0)]
            if i > 0:
                T, b = self.tau[i - 1]; w = y[b:b + len(T)]; nz = [j for j in np.where(w > 1e-9)[0][::-1] if T[j] + G > Lo[s]]; lo = []; c = 0.0
                for j in nz: lo.append((int(T[j]) + G, c)); c += w[j]
                lo.append((Lo[s], c))
            ya = np.concatenate([[0], y[NST:NST + NAST]]) + self.kappa * self.p; thr = 1 + self.kappa * self.base[s] - y[s - 1]
            res, lb, tr, nn = self.pr(s, self.Z, ya, stat, lo, hi, thr + extra, maxo)
            if tr: mxrc[s - 1] = max(0, thr - min(lb, thr)); self.trunc = True
            if res: mxrc[s - 1] = max(mxrc[s - 1], thr - res[0][0]); new += [r[1] for r in res]
        return mxrc, new
    def solve(self, dec, exact=True, extra=0.0):
        mask = self.mask(dec)
        if len(self.act) > self.maxact: self.cleanup()
        if len(self.act): self.h.changeColsBounds(len(self.act), np.arange(len(self.act), dtype=np.int32), np.zeros(len(self.act)), mask[self.act].astype(float))
        h = self.h; strat = self.s1; rounds = 0
        while True:
            h.setOptionValue('simplex_strategy', strat); t_ = time.time(); h.run(); self.tlp += time.time() - t_; self.lps += 1; s = h.getSolution(); y = np.maximum(np.array(s.row_dual), 0); val = self.h.getInfo().objective_function_value if len(self.act) else 0.0
            x = np.array(s.col_value); cov = x.sum(); rounds += 1
            if cov > NST - 1e-7 and (self.kappa == 0 or rounds > self.maxr): return 'ok', cov, x, y  # full coverage: enough guidance
            strat = self.s2
            rc = self.cst - self.At @ y; rc[~mask] = -1; J = []; tot = 0
            for q in range(1, NST + 1):
                b = np.where((self.st == q) & (rc > 1e-7))[0]
                if len(b): tot += rc[b].max(); J.append(b[np.argsort(-rc[b])[:self.per]])
            if y.sum() + tot < self.target - 1e-6 and not exact: return 'prune', y.sum() + tot, None, y
            if J:
                J = np.concatenate(J); J = J[~self.isact[J]]
                if len(J): self.add(J); continue
            if not exact: return ('prune' if y.sum() + tot < self.target - 1e-6 else 'ok'), val, np.array(s.col_value), y
            mxrc, new = self.price_exact(y, dec, extra); ub = y.sum() + mxrc.sum()
            idx = self.append(new)
            if len(idx): mask = np.concatenate([mask, self.mask(dec, idx[0])])
            if ub < self.target - 1e-6: return 'prune', ub, None, y
            if mxrc.max() < 1e-7: return 'ok', cov, x, y
            rc = self.cst[idx] - self.At[idx] @ y if len(idx) else np.zeros(0); J = idx[(rc > 1e-7) & mask[idx]] if len(idx) else idx
            if not len(J): return 'ok', cov, x, y
            self.add(J)
    def run(self, tl, exact=True, extra=0.0, verbose=True, maxnodes=10**9, restart=0, start=None, ckpt=''):
        t0 = time.time(); stack = [[tuple(d) for d in q] for q in start] if start else [[]]; last = t0; self.soft = 0; self.leaf = 0; self.trunc = False; maxd = 0; first = True; self.hist = []
        while stack:
            if ckpt and self.nodes % 5 == 0: self.save(stack, ckpt)
            if time.time() - t0 > tl or self.nodes >= maxnodes: self.save(stack, ckpt); return 'timeout', None
            if restart and self.nodes and self.nodes % restart == 0: stack = [[]]; self.hist.append(maxd); maxd = 0
            dec = stack.pop(); self.nodes += 1; maxd = max(maxd, len(dec)); r, v, x, y = self.solve(dec, exact, extra)
            if first: print(f'  Z {self.Z/1e6:.6f} root {r} cover {v:.5f} pool {len(self.ids)} rows {self.m} t {time.time()-t0:.1f}s', flush=True); first = False
            if verbose and time.time() - last > 60: last = time.time(); print(f'  {last-t0:.0f}s soft {self.soft} nodes {self.nodes} open {len(stack)} depth {len(dec)} pool {len(self.ids)} active {len(self.act)} lps {self.lps} lptime {self.tlp:.0f} exact {self.exact_calls} wnodes {self.wn} W {[(d[1],d[2],d[4]) for d in dec if d[0]==chr(87)]}', flush=True)
            if r == 'prune': continue
            nz = np.where(x > 1e-6)[0]; J = self.act[nz]; xv = x[nz]
            if v < NST - 1e-6 and self.kappa == 0: self.soft += 1; continue
            if len(J) == NST and xv.min() > 1 - 1e-5: return 'found', [self.ids[j] for j in J]
            wb = self.window_branch(J, xv)
            if wb:
                i, tau, nx, lv, rv = wb; L = dec + [('W', i, tau, nx, 0)]; Rr = dec + [('W', i, tau, nx, 1)]
                stack += [Rr, L] if lv < rv else [L, Rr]; self.wn += 1; continue
            f = {}
            for j, w in zip(J, xv):
                for i in self.ids[j]: k = (int(self.O[i, 0]), int(self.st[j])); f[k] = f.get(k, 0) + w
            fr = [(k, w) for k, w in f.items() if 1e-5 < w < 1 - 1e-5]
            if not fr: # same asteroids, different opportunities: every such column is complete, take the heaviest per station
                pick = [self.ids[max((w, j) for j, w in zip(J, xv) if self.st[j] == s)[1]] for s in range(1, 13)]
                if self.check(pick): return 'found', pick
                continue
            (a, s), w = max(fr, key=lambda q: 1 - 2 * abs(q[1] - 0.7) + self.rnd * self.rng.random())
            stack.append(dec + [(a, s, False)]); stack.append(dec + [(a, s, True)])
        return 'infeasible', None
    def save(self, stack, f):
        if f: import json; json.dump([[[int(v) if not isinstance(v, str) else v for v in d] for d in q] for q in stack], open(f, 'w'))
    def window_branch(self, J, xv, thr=0.04):
        best = None; sc = thr
        for i in range(11):
            a = self.st[J] == self.order[i]; b = self.st[J] == self.order[i + 1]; e = self.T1[J[a]]; we = xv[a]; s0 = self.T0[J[b]]; ws = xv[b]; ev = self.evt[i]
            for tau in np.unique(e)[:-1] if len(e) else []:
                k = np.searchsorted(ev, tau, side='right'); nx = int(ev[k]); lv = we[e > tau].sum(); rv = ws[s0 < nx + G].sum(); m = min(lv, rv)
                if m > sc: sc = m; best = (i, int(tau), nx, lv, rv)
        return best
    def check(self, pick):
        O = self.O; A = [O[i, 0] for c in pick for i in c]
        if len(A) != len(set(A)): return False
        W = {int(O[c[0], 1]): (O[list(c), 3].min(), O[list(c), 3].max()) for c in pick}
        return all(W[self.order[i + 1]][0] - W[self.order[i]][1] >= G for i in range(11))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--opps', default=HERE + '/../work/opps.txt'); ap.add_argument('--lib', default=HERE + '/../work/libpricer.so')
    ap.add_argument('--ref', help='line "value order(12) cuts(11)"'); ap.add_argument('--idx', type=int, default=0); ap.add_argument('--R', type=int, default=2000); ap.add_argument('--z', type=str); ap.add_argument('--tl', type=float, default=600)
    ap.add_argument('--seed', type=int, default=0); ap.add_argument('--rnd', type=float, default=0.0); ap.add_argument('--noexact', action='store_true'); ap.add_argument('--kappa', type=float, default=0.0); ap.add_argument('--restart', type=int, default=0); ap.add_argument('--ckpt', default=''); ap.add_argument('--part', default='0/1'); ap.add_argument('--maxnodes', type=int, default=10**9); ap.add_argument('--extra', type=float, default=0.0); ap.add_argument('--t0', type=float, default=0); ap.add_argument('--out', default='runs/ebp.sol'); ap.add_argument('--rootonly', action='store_true'); ap.add_argument('--savepool', default=''); ap.add_argument('files', nargs='*'); a = ap.parse_args()
    q = open(a.ref).read().split('\n')[a.idx].split(); od = list(map(int, q[1:13])); cuts = list(map(int, q[13:24])); files = a.files; tend = time.time() + a.tl
    print('order', od, flush=True)
    for zz in a.z.split(','):
        B = BP(a.opps, a.lib, od, cuts, a.R, files, float(zz), a.seed, a.rnd, a.kappa); n0 = len(B.ids); t = time.time()
        start = None; ck = a.ckpt
        if ck and os.path.exists(ck):
            import json; u, w = map(int, a.part.split('/')); start = [[tuple(d) for d in q] for q in json.load(open(ck))][u::w]; print('resume', len(start), 'open nodes', flush=True)
        if ck and a.part != '0/1': ck += '.part' + a.part[0]
        st, sol = B.run(tend - time.time(), not a.noexact, a.extra, maxnodes=1 if a.rootonly else a.maxnodes, restart=a.restart, start=start, ckpt=ck)
        print(f'Z {zz}: {st} nodes {B.nodes} time {time.time()-t:.1f}s pool {n0}->{len(B.ids)} exact calls {B.exact_calls} truncated {B.trunc} soft {B.soft} window nodes {B.wn} dive depths {B.hist}', flush=True)
        if a.savepool:
            with open(a.savepool, 'a') as f:
                for c in B.ids[n0:]: O = B.O[list(c)]; f.write(f"{O[0,1]} 0 {O[:,3].min()} {O[:,3].max()} " + ' '.join(map(str, c)) + '\n')
        if sol:
            ids = [i for c in sol for i in c]; v = min(int(B.O[list(c), 4:].sum(0).min()) for c in sol); assert B.check(sol)
            with open(a.out, 'a') as f: f.write(f"{v/1e6:.6f} {float(zz):.6f} {a.seed} 0 {time.time()-a.t0:.3f} {time.time()-t:.3f} {B.nodes} " + ' '.join(map(str, od)) + ' ' + ' '.join('%d:%d:%d' % tuple(B.O[i, :3]) for i in sorted(ids)) + '\n')
            print(f'  SOLUTION {v/1e6:.6f}', flush=True)
