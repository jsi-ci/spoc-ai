"""Exact branch-and-price for one fixed window pattern at a time, sharing one pool of loads.

For every pattern (order + cuts) and a target Z decide whether an integer schedule with all masses >= Z
exists: 'ruled out' (Lagrangian bound < 12 in every leaf), 'found', or 'open' (limits reached).
"""
import sys, time, argparse, json, os
import numpy as np, highspy
from scipy.sparse import csr_matrix, vstack
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from exact_bp import Pricer, G, NST, NAST

class Store:
    def __init__(self, opps, files, Zmin, cache=None):
        self.O = np.loadtxt(opps, skiprows=1).astype(np.int64); self.key = set(); self.ids = []
        self.st = np.zeros(0, np.int8); self.val = np.zeros(0, np.int64); self.T0 = np.zeros(0, np.int64); self.T1 = np.zeros(0, np.int64); self.Mem = np.zeros((0, NAST + 1), bool); self.At = csr_matrix((0, NST + NAST)); self.Zmin = round(Zmin * 1e6)
        c = []
        for f in files:
            with open(f) as h:
                for l in h: c.append(tuple(sorted(map(int, l.split()[4:]))))
        self.append(c)
    def append(self, cand):
        new = []
        for t in cand:
            if t not in self.key: self.key.add(t); new.append(t)
        if not new: return np.zeros(0, np.int64)
        O = self.O; ln = np.array([len(t) for t in new]); fl = np.concatenate([np.array(t) for t in new]); ptr = np.r_[0, np.cumsum(ln)]
        v = np.minimum.reduce([np.add.reduceat(O[fl, j], ptr[:-1]) for j in (4, 5, 6)]); t0 = np.minimum.reduceat(O[fl, 3], ptr[:-1]); t1 = np.maximum.reduceat(O[fl, 3], ptr[:-1]); s = O[fl[ptr[:-1]], 1]
        n0 = len(self.ids); self.ids += new; row = np.repeat(np.arange(len(new)), ln); M = np.zeros((len(new), NAST + 1), bool); M[row, O[fl, 0]] = True
        S = csr_matrix((np.ones(len(new) + len(fl)), (np.r_[np.arange(len(new)), row], np.r_[s - 1, NST + O[fl, 0] - 1])), shape=(len(new), NST + NAST))
        self.At = vstack([self.At, S]).tocsr(); self.st = np.r_[self.st, s.astype(np.int8)]; self.val = np.r_[self.val, v]; self.T0 = np.r_[self.T0, t0]; self.T1 = np.r_[self.T1, t1]; self.Mem = np.concatenate([self.Mem, M]); return np.arange(n0, len(self.ids))

class PatternBP:
    def __init__(self, store, pr, order, cuts, Z, per=25, maxact=5000):
        self.S = store; self.pr = pr; self.order = order; self.Z = round(Z * 1e6); self.per = per; self.maxact = maxact; c = [-G] + list(cuts) + [80000]
        self.lo = {s: c[i] + G for i, s in enumerate(order)}; self.hi = {s: c[i + 1] for i, s in enumerate(order)}; S = store
        L = np.array([0] + [self.lo[s] for s in range(1, 13)]); H = np.array([0] + [self.hi[s] for s in range(1, 13)])
        self.sel = np.where((S.val >= self.Z) & (S.T0 >= L[S.st]) & (S.T1 <= H[S.st]))[0]; self.n = len(self.sel); self.refresh()
        h = self.h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('threads', 1); h.setOptionValue('presolve', 'off')
        for _ in range(NST + NAST): h.addRow(-1e30, 1.0, 0, np.array([], dtype=np.int32), np.array([]))
        h.changeObjectiveSense(highspy.ObjSense.kMaximize); self.act = np.zeros(0, np.int64); self.isact = np.zeros(self.n, bool); self.nodes = 0; self.lps = 0; self.ex = 0; self.newc = 0; self.trunc = 0; self.soft = 0
    def refresh(self):
        S = self.S; self.At = S.At[self.sel]; self.st = S.st[self.sel]; self.Mem = S.Mem[self.sel]; self.sb = [np.where(self.st == s)[0] for s in range(1, 13)]
    def extend(self, gi):
        S = self.S; gi = gi[S.val[gi] >= self.Z]
        if not len(gi): return np.zeros(0, np.int64)
        n0 = len(self.sel); self.sel = np.r_[self.sel, gi]; self.At = vstack([self.At, S.At[gi]]).tocsr(); self.st = np.r_[self.st, S.st[gi]]; self.Mem = np.concatenate([self.Mem, S.Mem[gi]]); self.isact = np.r_[self.isact, np.zeros(len(gi), bool)]; self.sb = [np.where(self.st == s)[0] for s in range(1, 13)]; return np.arange(n0, len(self.sel))
    def mask(self, dec, frm=0):
        st = self.st[frm:]; M = self.Mem[frm:]; ok = np.ones(len(st), bool)
        for a, s, yes in dec: ok &= (M[:, a] == (st == s)) if yes else ~(M[:, a] & (st == s))
        return ok
    def add(self, J):
        S = self.At[J]; k = len(J); self.h.addCols(k, np.ones(k), np.zeros(k), np.ones(k), S.nnz, S.indptr[:-1].astype(np.int32), S.indices.astype(np.int32), S.data); self.act = np.r_[self.act, J]; self.isact[J] = True
    def cleanup(self):
        s = self.h.getSolution(); rc = 1 - self.At[self.act] @ np.maximum(np.array(s.row_dual), 0); keep = np.array([b == highspy.HighsBasisStatus.kBasic for b in self.h.getBasis().col_status]) | (np.array(s.col_value) > 1e-9)
        k = np.argsort(np.where(keep, 10, rc)); kill = np.sort(k[:len(k) - self.maxact // 2]); kill = kill[~keep[kill]]; self.h.deleteCols(len(kill), kill.astype(np.int32)); self.isact[self.act[kill]] = False; self.act = np.delete(self.act, kill)
    def exact(self, y, dec, maxo=40, extra=0.0005):
        self.ex += 1; mx = np.zeros(NST); new = []; ya = np.r_[0, y[NST:]]
        for s in self.order:
            stat = np.zeros(NAST + 1, np.int32)
            for a, q, yes in dec:
                if yes: stat[a] = 1 if q == s else -1
                elif q == s and stat[a] == 0: stat[a] = -1
            thr = 1 - y[s - 1]; res, lb, tr, nn = self.pr(s, self.Z, ya, stat, [(self.lo[s], 0.0)], [(self.hi[s], 0.0)], thr + extra, maxo)
            if tr: self.trunc += 1; mx[s - 1] = max(0, thr - min(lb, thr))
            if res: mx[s - 1] = max(mx[s - 1], thr - res[0][0]); new += [r[1] for r in res]
        return mx, new
    def solve(self, dec, exact=True):
        mask = self.mask(dec)
        if len(self.act) > self.maxact: self.cleanup()
        if len(self.act): self.h.changeColsBounds(len(self.act), np.arange(len(self.act), dtype=np.int32), np.zeros(len(self.act)), mask[self.act].astype(float))
        while True:
            self.h.setOptionValue('simplex_strategy', 1); self.h.run(); self.lps += 1; s = self.h.getSolution(); y = np.maximum(np.array(s.row_dual), 0); x = np.array(s.col_value); cov = x.sum()
            if cov > NST - 1e-7: return 'ok', cov, x, y
            rc = 1 - self.At @ y; rc[~mask] = -1; J = []; tot = 0
            for b in self.sb:
                q = b[rc[b] > 1e-7]
                if len(q): tot += rc[q].max(); J.append(q[np.argsort(-rc[q])[:self.per]])
            if J and not (y.sum() + tot < NST - 1e-6):
                J = np.concatenate(J); J = J[~self.isact[J]]
                if len(J): self.add(J); continue
            if not exact: return ('prune' if y.sum() + tot < NST - 1e-6 else 'ok'), cov, x, y
            mx, new = self.exact(y, dec); ub = y.sum() + np.maximum(mx, 0).sum(); g = self.S.append(new); self.newc += len(g); idx = self.extend(g)
            if len(idx): mask = np.r_[mask, self.mask(dec, idx[0])]
            if ub < NST - 1e-6: return 'prune', ub, None, y
            rc = 1 - self.At @ y; J = np.where((rc > 1e-7) & mask & ~self.isact)[0]
            if not len(J): return 'ok', cov, x, y
            self.add(J[np.argsort(-rc[J])[:400]])
    ckpt = ''
    def save(self, stack):
        if self.ckpt: json.dump([[[int(d[0]), int(d[1]), bool(d[2])] for d in q] for q in stack], open(self.ckpt, 'w'))
    def run(self, tl, maxnodes=10**9, exact=True, start=None):
        t0 = time.time(); stack = [[tuple(d) for d in q] for q in start] if start else [[]]; root = None; self.stack = stack
        while stack:
            if time.time() - t0 > tl or self.nodes >= maxnodes: return 'open', root, len(stack)
            if self.nodes and self.nodes % 10 == 0: self.save(stack)
            if self.nodes and self.nodes % 10 == 0: print(f'   {time.time()-t0:.0f}s nodes {self.nodes} open {len(stack)} depth {len(stack[-1])} cols {len(self.sel)} top-level {[(d[0], d[1], int(d[2])) for d in stack[0][:4]]}', flush=True)
            dec = stack.pop(); self.nodes += 1; r, v, x, y = self.solve(dec, exact)
            if root is None: root = (r, round(float(v), 5))
            if r == 'prune': continue
            if v < NST - 1e-6: self.soft += 1; continue  # pricer node limit reached: closed, but not proved
            nz = np.where(x > 1e-6)[0]; J = self.act[nz]; xv = x[nz]; f = {}
            for j, w in zip(J, xv):
                for a in np.where(self.Mem[j])[0]: k = (int(a), int(self.st[j])); f[k] = f.get(k, 0) + w
            fr = [(k, w) for k, w in f.items() if 1e-5 < w < 1 - 1e-5]
            if not fr: self.sol = [self.S.ids[self.sel[max((w, j) for j, w in zip(J, xv) if self.st[j] == s)[1]]] for s in range(1, 13)]; return 'found', root, len(stack)
            (a, s), w = max(fr, key=lambda q: 1 - 2 * abs(q[1] - 0.7)); stack.append(dec + [(a, s, False)]); stack.append(dec + [(a, s, True)])
        return ('ruled out' if not self.soft else 'ruled out*'), root, 0

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--opps', default=HERE + '/../work/opps.txt'); ap.add_argument('--lib', default=HERE + '/../work/libpricer.so'); ap.add_argument('--patterns'); ap.add_argument('--z', type=float); ap.add_argument('--first', type=int, default=0); ap.add_argument('--stride', type=int, default=1)
    ap.add_argument('--tl', type=float, default=500); ap.add_argument('--per', type=float, default=30); ap.add_argument('--maxnodes', type=int, default=10**9); ap.add_argument('--ckpt', default=''); ap.add_argument('--part', default='0/1'); ap.add_argument('--exmax', type=float, default=0); ap.add_argument('--only', type=int, default=-1); ap.add_argument('--noexact', action='store_true'); ap.add_argument('--t0', type=float, default=0); ap.add_argument('--res'); ap.add_argument('--out', default='runs/pbp.sol'); ap.add_argument('--savepool', default=''); ap.add_argument('files', nargs='*'); a = ap.parse_args()
    T = time.time(); S = Store(a.opps, a.files, a.z)
    if a.exmax > 0 and a.only >= 0:  # keep only loads that waste little dual value for this pattern
        from exact_bp import assignment_duals
        q = open(a.patterns).read().split('\n')[a.only].split(); od = list(map(int, q[1:13])); cu = list(map(int, q[13:24])); zz, p, lam = assignment_duals(S.O, od, cu); ex = S.Mem @ p - np.r_[0, lam.sum(1) * a.z][S.st]
        c = np.array([0] + [([-G] + cu + [80000])[od.index(s) + 1] for s in range(1, 13)]); b = np.array([0] + [([-G] + cu)[od.index(s)] + G for s in range(1, 13)]); k = np.where((ex <= a.exmax) & (S.T0 >= b[S.st]) & (S.T1 <= c[S.st]) & (S.val >= S.Zmin))[0]; print('kept', len(k), 'of', len(S.ids))
        S.ids = [S.ids[i] for i in k]; S.key = set(S.ids); S.st = S.st[k]; S.val = S.val[k]; S.T0 = S.T0[k]; S.T1 = S.T1[k]; S.Mem = S.Mem[k]; S.At = S.At[k]
    pr = Pricer(a.lib, a.opps); n0 = len(S.ids); print(f'pool {n0} loaded {time.time()-T:.1f}s', flush=True)
    done = {}
    if os.path.exists(a.res):
        for l in open(a.res):
            d = json.loads(l)
            if d['z'] == a.z: done[d['key']] = d
    L = [l.split() for l in open(a.patterns)]
    for i in ([a.only] if a.only >= 0 else range(a.first, len(L), a.stride)):
        if time.time() - T > a.tl: break
        key = ' '.join(L[i][1:24]); dn = done.get(key)
        if dn and (dn['status'] != 'open' or dn['limit'] >= a.per): continue
        od = list(map(int, L[i][1:13])); cuts = list(map(int, L[i][13:24])); t = time.time(); B = PatternBP(S, pr, od, cuts, a.z); start = None; B.ckpt = a.ckpt + (f'.part{a.part[0]}' if a.ckpt and a.part != '0/1' else '')
        if a.ckpt and os.path.exists(a.ckpt): start = json.load(open(a.ckpt)); u, w = map(int, a.part.split('/')); start = start[u::w]; print('resume', len(start), 'open nodes', flush=True)
        st, root, opn = B.run(min(a.per, a.tl - (t - T) + 5), a.maxnodes, not a.noexact, start)
        if a.ckpt: json.dump([[[int(d[0]), int(d[1]), bool(d[2])] for d in q] for q in B.stack], open(a.ckpt + (f'.part{a.part[0]}' if a.part != '0/1' else ''), 'w'))
        d = dict(idx=i, key=key, z=a.z, lp=float(L[i][0]), status=st, root=root, open=opn, nodes=B.nodes, lps=B.lps, exact=B.ex, trunc=B.trunc, soft=B.soft, cols=B.n, new=B.newc, sec=round(time.time() - t, 1), limit=a.per, elapsed=round(time.time() - a.t0, 1))
        print(json.dumps({k: v for k, v in d.items() if k not in ('key', 'z')}), flush=True)
        with open(a.res, 'a') as f: f.write(json.dumps(d) + '\n')
        if st == 'found':
            O = S.O; ids = [q for c in B.sol for q in c]; v = min(int(O[list(c), 4:].sum(0).min()) for c in B.sol); assert len({O[q, 0] for q in ids}) == len(ids); print('  SOLUTION', v / 1e6, flush=True)
            with open(a.out, 'a') as f: f.write(f"{v/1e6:.6f} {a.z:.6f} 0 {i} {time.time()-a.t0:.3f} {time.time()-t:.3f} {B.nodes} " + ' '.join(map(str, od)) + ' ' + ' '.join('%d:%d:%d' % tuple(O[q, :3]) for q in sorted(ids)) + '\n')
    if a.savepool:
        with open(a.savepool, 'a') as f:
            for j in range(n0, len(S.ids)): f.write(f"{S.st[j]} 0 {S.T0[j]} {S.T1[j]} " + ' '.join(map(str, S.ids[j])) + '\n')
