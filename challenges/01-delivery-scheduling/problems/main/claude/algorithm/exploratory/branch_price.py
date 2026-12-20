"""Branch-and-price style search over a pool of single-station loads.

Threshold question: is there one load per station, all with min mass >= Z, pairwise disjoint in
asteroids and with compatible windows?  LP relaxation = maximum (fractional) number of stations
covered; a node is pruned as soon as its Lagrangian bound proves coverage < 12.
Branching: "asteroid a is delivered to station s" yes/no (depth first, yes first).
"""
import sys, time, json, argparse
import numpy as np, highspy
from scipy.sparse import csc_matrix
G = 1001

class Pool:
    def __init__(self, opps, files, order, exmax=None):
        self.O = np.loadtxt(opps, skiprows=1).astype(np.int64)
        self.order = order; self.pos = {s: i for i, s in enumerate(order)}
        self.seen = set(); self.cols = []
        for f in files: self.read(f)
    def read(self, f):
        for l in open(f):
            q = l.split(); ids = tuple(sorted(map(int, q[4:])))
            if ids in self.seen: continue
            self.seen.add(ids)
            self.cols.append((int(q[0]), int(q[2]), int(q[3]), ids, int(self.O[list(ids), 4:].sum(0).min())))
    def matrix(self, Z):
        z = round(Z * 1e6); cs = [c for c in self.cols if c[4] >= z]
        n = len(cs); st = np.array([c[0] for c in cs]); t0 = np.array([c[1] for c in cs]); t1 = np.array([c[2] for c in cs])
        r = [st - 1]; c = [np.arange(n)]
        ln = np.array([len(k[3]) for k in cs]); allid = np.concatenate([np.array(k[3]) for k in cs])
        r.append(12 + self.O[allid, 0] - 1); c.append(np.repeat(np.arange(n), ln)); m = 352
        for i in range(11):
            A = np.where(st == self.order[i])[0]; B = np.where(st == self.order[i + 1])[0]
            taus = np.unique(t1[A]); prev = None
            for tau in taus[::-1]:
                early = B[t0[B] < tau + G]
                if not len(early): continue
                if len(early) == prev:  # same conflicts as a later tau: extend that row instead
                    r[-2] = r[-2]; 
                prev = len(early); late = A[t1[A] >= tau]
                r += [np.full(len(late), m), np.full(len(early), m)]; c += [late, early]; m += 1
        r = np.concatenate(r); c = np.concatenate(c)
        M = csc_matrix((np.ones(len(r)), (r, c)), shape=(m, n)); M.data[:] = 1
        return cs, st, M

class BP:
    def __init__(self, pool, Z, seed=0, log=None, rnd=0.0):
        self.Z = Z; self.cs, self.st, self.A = pool.matrix(Z); self.At = self.A.T.tocsr(); self.Ar = self.A.tocsr()
        self.m, self.n = self.A.shape; self.rng = np.random.default_rng(seed); self.nodes = 0; self.log = log; self.rnd = rnd
        h = self.h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('threads', 1); h.setOptionValue('presolve', 'off')
        for _ in range(self.m): h.addRow(-1e30, 1.0, 0, np.array([], dtype=np.int32), np.array([]))
        h.changeObjectiveSense(highspy.ObjSense.kMaximize)
        self.act = np.zeros(0, dtype=np.int64); self.isact = np.zeros(self.n, bool); self.sbeg = [np.where(self.st == s)[0] for s in range(1, 13)]
        self.memb = {}
    def member(self, a):
        if a not in self.memb:
            v = np.zeros(self.n, bool); v[self.Ar.indices[self.Ar.indptr[11 + a]:self.Ar.indptr[12 + a]]] = True; self.memb[a] = v
        return self.memb[a]
    def add(self, J):
        S = self.A[:, J]; k = len(J)
        self.h.addCols(k, np.ones(k), np.zeros(k), np.ones(k), S.nnz, S.indptr[:-1].astype(np.int32), S.indices.astype(np.int32), S.data)
        self.act = np.concatenate([self.act, J]); self.isact[J] = True
    def solve(self, mask):
        """returns (status, value, x on active, y)"""
        if len(self.act):
            self.h.changeColsBounds(len(self.act), np.arange(len(self.act), dtype=np.int32), np.zeros(len(self.act)), mask[self.act].astype(float))
        while True:
            self.h.run(); s = self.h.getSolution(); y = np.maximum(np.array(s.row_dual), 0) if self.m else 0
            val = self.h.getInfo().objective_function_value if len(self.act) else 0.0
            rc = 1 - self.At @ y; rc[~mask] = -1
            mx = [max(0.0, rc[b].max()) if len(b) else 0.0 for b in self.sbeg]
            ub = float(y.sum()) + sum(mx)
            if ub < 12 - 1e-6: return 'prune', ub, None, y
            if max(mx) < 1e-7: return 'ok', val, np.array(s.col_value), y
            J = []
            for b in self.sbeg:
                q = b[rc[b] > 1e-7]
                if len(q): J.append(q[np.argsort(-rc[q])[:60]])
            J = np.concatenate(J); J = J[~self.isact[J]]
            if not len(J): return 'ok', val, np.array(s.col_value), y
            self.add(J)
    def run(self, tl, verbose=True, dive_nodes=None):
        self.t0 = time.time(); root = np.ones(self.n, bool); stack = [(root, 0, [])]; best = None; maxint = 0; last = time.time(); lb0 = None
        while stack:
            if time.time() - self.t0 > tl: return 'timeout', None
            mask, d, dec = stack.pop(); self.nodes += 1
            if any(not mask[b].any() for b in self.sbeg): continue
            r, v, x, y = self.solve(mask)
            if lb0 is None: lb0 = (r, v); print(f'  Z {self.Z} cols {self.n} root {r} {v:.5f} t {time.time()-self.t0:.1f} active {len(self.act)}', flush=True)
            if verbose and time.time() - last > 30:
                last = time.time(); print(f'  {last-self.t0:.0f}s nodes {self.nodes} open {len(stack)} depth {d} active {len(self.act)} maxint {maxint}', flush=True)
            if r == 'prune': continue
            nz = np.where(x > 1e-6)[0]; J = self.act[nz]; xv = x[nz]; maxint = max(maxint, int((xv > 1 - 1e-6).sum()))
            if len(J) == 12 and xv.min() > 1 - 1e-5: return 'found', [self.cs[j] for j in J]
            # fractional asteroid/station memberships
            f = {}
            for j, w in zip(J, xv):
                s = self.st[j]
                for i in self.cs[j][3]: k = (int(self.O_ast(i)), int(s)); f[k] = f.get(k, 0) + w
            fr = [(k, w) for k, w in f.items() if 1e-5 < w < 1 - 1e-5]
            if fr:
                k, w = max(fr, key=lambda q: (1 - 2 * abs(q[1] - 0.7)) + self.rnd * self.rng.random())
                a, s = k; has = self.member(a); inS = self.st == s
                yes = mask & ~(inS & ~has) & ~(~inS & has); no = mask & ~(inS & has)
                stack.append((no, d + 1, None)); stack.append((yes, d + 1, None))
            else:  # same asteroid sets but different opportunities / windows: branch on a column
                j = J[np.argmax(np.where(xv < 1 - 1e-5, xv, 0))]
                yes = mask.copy(); yes[self.st == self.st[j]] = False; yes[j] = True; no = mask.copy(); no[j] = False
                stack.append((no, d + 1, None)); stack.append((yes, d + 1, None))
        return 'infeasible', None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--opps', default='work/opps.txt'); ap.add_argument('--order'); ap.add_argument('--z', type=float)
    ap.add_argument('--tl', type=float, default=300); ap.add_argument('--out', default='runs/bp.sol'); ap.add_argument('--seed', type=int, default=0); ap.add_argument('--rnd', type=float, default=0.0)
    ap.add_argument('--t0', type=float, default=0); ap.add_argument('files', nargs='+'); a = ap.parse_args()
    od = list(map(int, a.order.split(','))); P = Pool(a.opps, a.files, od); Z = a.z; tend = time.time() + a.tl
    while time.time() < tend:
        B = BP(P, Z, a.seed, rnd=a.rnd); B.O_ast = lambda i: P.O[i, 0]
        st, sol = B.run(tend - time.time()); print(f'Z {Z:.6f}: {st} nodes {B.nodes} time {time.time()-B.t0:.1f}', flush=True)
        if st != 'found': break
        v = min(c[4] for c in sol); trip = sorted((int(P.O[i, 0]), int(P.O[i, 1]), int(P.O[i, 2])) for c in sol for i in c[3])
        with open(a.out, 'a') as f: f.write(f"{v/1e6:.6f} {Z:.6f} {a.seed} 0 {time.time()-a.t0:.3f} {time.time()-B.t0:.3f} {B.nodes} " + ' '.join(map(str, od)) + ' ' + ' '.join('%d:%d:%d' % t for t in trip) + '\n')
        print(f'  SOLUTION {v/1e6:.6f}', flush=True); Z = (v + 1) / 1e6
if __name__ == '__main__': main()
