#!/usr/bin/env python3
"""
Optimizer for ESA SpOC 4 "Luna Tomato Advertising" (problem: tie-breaker).

Pipeline
  1. Exact enumeration: with a 10-sample occultation box on a 2710-sample grid the signal of one
     spacecraft is piecewise constant in its phase, so every distinct (orbit, phase) "column" is listed.
  2. LP relaxation by column generation (HiGHS) for a fixed fleet size K -> dual prices, lower bound.
  3. Reduced-cost filter: keep only the columns the LP says can plausibly be in a good fleet.
  4. Parallel tempering with slice-sampled heat-bath moves: take one spacecraft out and draw
     its replacement from the whole kept pool so that the Boltzmann distribution stays invariant.
  5. Each complete candidate fleet that is scored is scored by ESA's own `fitness` and logged to CSV.
  K is lowered by one each time a feasible fleet is found.

Usage:  python luna_opt.py --official ./official --out ./results --time 1800
"""
import argparse, csv, json, multiprocessing as mp, os, queue, sys, time
import numpy as np
import numba as nb

PAD, L = 16, 10          # signal padding, box length in samples
BLK = 1024               # block length of the vectorised column scans
FASTMATH = dict(cache=True, fastmath=True)


# --------------------------------------------------------------------------- official evaluator
def load_official(path):
    sys.path.insert(0, os.path.abspath(path))
    import matplotlib
    matplotlib.use("Agg")
    import lta_udp                      # unmodified ESA file; reads data/spoc4/cmc/*.txt next to it
    return lta_udp.udp


def build_chromosome(udp, cols):
    """cols: iterable of (orbit index, phase) -> official decision vector of length 4674."""
    n = udp.num_orbits
    x = np.zeros(n * (1 + udp.max_per_orbit))
    for o, p in cols:
        k = int(x[o])
        assert k < udp.max_per_orbit
        x[n + o * udp.max_per_orbit + k] = p
        x[o] += 1
    lb, ub = udp.get_bounds()
    assert np.all(x >= lb) and np.all(x <= ub)
    return x


# --------------------------------------------------------------------------- column enumeration
@nb.njit(cache=True)
def _orbit_columns(T, w, f1, f2, two, sg, gmin):
    """All distinct columns of one orbit whose stand-alone gain is >= gmin."""
    n = len(T); dt = T[1]; p1 = 1.0 / f1; p2 = 1.0 / f2; tp = 2 * np.pi
    b = [0.0, tp]
    for i in range(n):                                  # phases at which a box edge crosses a sample
        b.append(tp * (1 - ((T[i] + w / 2) % p1) / p1))
        b.append(tp * (1 - ((T[i] - w / 2 + 10 * p1) % p1) / p1))
    if two:
        for s in (-0.5, 0.5):
            for i in range(n):
                c = (T[i] + s * w) / p2 - np.pi
                ph = c + np.ceil(-c)
                while ph < tp:
                    if ph >= 0:
                        b.append(ph)
                    ph += 1.0
    b = np.sort(np.array(b))
    W0 = np.zeros(len(sg), np.int64)
    for i in range(len(sg) - L + 1):
        W0[i] = sg[i:i + L].sum()
    phs = [0.0]; cntp = [0]; cnto = [0]; pos = [0]; ovs = [0]
    st = np.zeros(256, np.int64)
    for q in range(len(b) - 1):
        if b[q + 1] - b[q] < 4e-6:                       # the official box edge is a 1e-6-wide ramp: skip
            continue                                     # slivers whose midpoint would sit on a ramp
        ph = 0.5 * (b[q] + b[q + 1])                     # interval midpoint: away from every edge
        if ph <= 0 or ph >= tp:
            continue
        ns = 0
        for tr in range(2 if two else 1):
            c, p = ((tp - ph) / tp * p1, p1) if tr == 0 else ((ph + np.pi) * p2, p2)
            k = int(np.floor((-w / 2 - c) / p)) - 1
            while True:
                x = c + k * p
                k += 1
                if x - w / 2 > T[n - 1]:
                    break
                a = int(np.ceil((x - w / 2) / dt))
                if a <= -L or a >= n:
                    continue
                st[ns] = a + PAD; ns += 1
        s = np.sort(st[:ns]); g = 0; no = 0
        for k in range(ns):
            g += W0[s[k]]
            if k and s[k] - s[k - 1] < L:                 # the two trains overlap: count the union
                for z in range(s[k], s[k - 1] + L):
                    g -= sg[z]
        if g < gmin:
            continue
        for k in range(ns):
            pos.append(s[k])
            if k and s[k] - s[k - 1] < L:
                for z in range(s[k], s[k - 1] + L):
                    ovs.append(z); no += 1
        phs.append(ph); cntp.append(ns); cnto.append(no)
    return np.array(phs)[1:], np.array(cntp)[1:], np.array(cnto)[1:], np.array(pos)[1:], np.array(ovs)[1:]


class Columns:
    """Flat arrays describing columns: box starts pos[off[c]:off[c+1]], self-overlap samples ovs[...]."""
    KEYS = ("orb", "ph", "off", "pos", "oof", "ovs")

    def __init__(self, orb, ph, off, pos, oof, ovs):
        self.orb, self.ph, self.off, self.pos, self.oof, self.ovs = orb, ph, off, pos, oof, ovs
        self.M = len(orb)

    @classmethod
    def enumerate(cls, udp, sg, gmin):
        T = udp.t * 86400 / udp.TU; w = udp.width * 86400 / udp.TU
        nd, nl, na = udp.num_dro, udp.num_lyap, udp.num_axial
        F1 = np.r_[udp.frequencies_dro, udp.frequencies_lyap[:nl], udp.frequencies_axial[:na]]
        F2 = np.r_[udp.frequencies_dro, udp.frequencies_lyap[nl:], udp.frequencies_axial[na:]]
        parts = [_orbit_columns(T, w, F1[o], F2[o], o >= nd, sg, gmin) for o in range(nd + nl + na)]
        orb = np.concatenate([np.full(len(p[0]), o, np.int32) for o, p in enumerate(parts)])
        cat = [np.concatenate([p[i] for p in parts]) for i in range(5)]
        return cls(orb, cat[0], np.r_[0, np.cumsum(cat[1])].astype(np.int64), cat[3].astype(np.int32),
                   np.r_[0, np.cumsum(cat[2])].astype(np.int64), cat[4].astype(np.int32))

    def price(self, v):
        """Sum of v over the samples each column covers."""
        c = np.r_[0.0, np.cumsum(v)]; S = len(v)
        W = c[np.minimum(np.arange(S) + L, S)] - c[:S]
        r = np.add.reduceat(W[self.pos], self.off[:-1])
        if len(self.ovs):
            who = np.repeat(np.arange(self.M), np.diff(self.oof))
            r -= np.bincount(who, weights=v[self.ovs], minlength=self.M)
        return r

    def samples(self, c):
        return np.unique(np.concatenate([np.arange(p, p + L) for p in self.pos[self.off[c]:self.off[c + 1]]]))

    def subset(self, ids):
        def take(off, arr):
            ln = np.diff(off)[ids]; new = np.r_[0, np.cumsum(ln)]
            return new.astype(np.int64), arr[np.repeat(off[ids] - new[:-1], ln) + np.arange(new[-1])]
        o1, p1 = take(self.off, self.pos); o2, p2 = take(self.oof, self.ovs)
        return Columns(self.orb[ids], self.ph[ids], o1, p1, o2, p2)

    def dump(self):
        return {k: getattr(self, k) for k in self.KEYS}


# --------------------------------------------------------------------------- LP relaxation
class CoverLP:
    """min  uncovered ON samples + covered OFF samples   s.t.  sum x <= K   (columns priced in lazily)."""

    def __init__(self, cols, sg):
        import highspy
        self.c, self.sg = cols, sg; self.on = np.flatnonzero(sg > 0); self.m = len(self.on)
        self.rid = -np.ones(len(sg), int); self.rid[self.on] = np.arange(self.m)
        self.h = h = highspy.Highs(); h.setOptionValue("output_flag", False)
        for _ in range(self.m): h.addRow(1.0, highspy.kHighsInf, 0, [], [])
        h.addRow(-highspy.kHighsInf, 1.0, 0, [], []); self.inf = highspy.kHighsInf
        for s in range(self.m): h.addCol(1.0, 0, highspy.kHighsInf, 1, [s], [1.0])
        self.inn = set(); self._add(np.argsort(-cols.price(sg.astype(float)))[:3000:3])

    def _add(self, js):
        for j in js:
            j = int(j)
            if j in self.inn: continue
            self.inn.add(j); s = self.c.samples(j); r = self.rid[s]; r = r[r >= 0]
            self.h.addCol(float(np.sum(self.sg[s] < 0)), 0, self.inf, len(r) + 1,
                          np.r_[r, self.m].astype(np.int32), np.ones(len(r) + 1))

    def solve(self, K, tol=1e-2):
        self.h.changeRowBounds(self.m, -self.inf, float(K)); rng = np.random.default_rng(0)
        while True:
            self.h.run(); d = np.array(self.h.getSolution().row_dual)
            obj = self.h.getInfo().objective_function_value
            v = np.where(self.sg < 0, -1.0, 0.0); v[self.on] = d[:self.m]
            rc = -(self.c.price(v) + d[self.m])
            neg = np.flatnonzero(rc < -tol)
            neg = neg[[int(j) not in self.inn for j in neg]] if len(neg) < 20000 else neg
            if len(neg) == 0:
                return obj, rc
            neg = neg[np.argsort(rc[neg])][:1500]
            self._add(np.r_[neg[:200], rng.permutation(neg)[:200]])


# --------------------------------------------------------------------------- parallel tempering kernels
@nb.njit(cache=True)
def _index(M, S, off, pos):
    """inverted index sample -> columns (unsigned, so Numba skips negative-index handling)"""
    pc = np.zeros(S + 1, np.int64); lst = np.zeros(len(pos), np.uint32)
    for p in pos: pc[p + 1] += 1
    for i in range(S): pc[i + 1] += pc[i]
    q = pc[:-1].copy()
    for c in range(M):
        for k in range(off[c], off[c + 1]):
            lst[q[pos[k]]] = c; q[pos[k]] += 1
    return pc, lst


@nb.njit(**FASTMATH)
def _bump(g, lst, a, b, s):
    s16 = np.int16(s)
    for z in range(np.uint64(a), np.uint64(b)):
        j = lst[z]; g[j] = np.int16(g[j] + s16)


@nb.njit(cache=True)
def _apply(c, d, cnt, useo, g, sg, orb, off, pos, pc, lst, oc, olst, dv):
    """add (d=1) or remove (d=-1) column c; keep the marginal gain g[] of every column up to date"""
    useo[orb[c]] += d; dE = 0
    for k in range(off[c], off[c + 1]):
        p = pos[k]; anyc = False
        for q in range(L):
            o = cnt[p + q]; cnt[p + q] = o + d; e = 0
            if (o == 0) != (o + d == 0):
                e = sg[p + q] if o + d == 0 else -sg[p + q]
                anyc = anyc or e != 0; dE += e
            dv[q + 1] = e
        if not anyc:
            continue
        for q in range(L):
            if dv[q + 1] and oc[p + q + 1] > oc[p + q]: _bump(g, olst, oc[p + q], oc[p + q + 1], -dv[q + 1])
        for q in range(L): dv[q + 1] += dv[q]                    # prefix sums, dv[0] = 0
        for a in range(-L + 1, L):
            s = dv[min(L, a + L)] - dv[max(0, a)]
            if s and 0 <= p + a < len(pc) - 1: _bump(g, lst, pc[p + a], pc[p + a + 1], s)
    return dE                                                     # change in mismatches


@nb.njit(**FASTMATH)
def _top(g):
    m = np.int16(-32000)
    for i in range(g.shape[0]):
        v = g[i]
        if v > m: m = v
    return np.int64(m)


@nb.njit(**FASTMATH)
def _count(g, th):
    """how many entries of g (length <= BLK) are >= th"""
    n = np.int16(0); t = np.int16(th)
    for i in range(g.shape[0]): n = np.int16(n + np.int16(g[i] >= t))
    return np.int64(n)


@nb.njit(cache=True)
def _draw(g, th, bc):
    """uniform draw among the columns whose gain is >= th"""
    tot = 0
    for i in range(len(bc)):
        bc[i] = _count(g[i * BLK:(i + 1) * BLK], th); tot += bc[i]
    r = int(np.random.random() * tot); i = 0
    while r >= bc[i]: r -= bc[i]; i += 1
    j = i * BLK
    while True:
        if g[j] >= th:
            if r == 0: return j
            r -= 1
        j += 1


@nb.njit(cache=True)
def _sample(g, T, c, useo, orb, bc):
    """New column for the free slot (c = its previous column, already taken out).
    T > 0: two slice-sampling draws, which leave the Boltzmann law exp(gain/T) over all columns invariant.
    T = 0 or c < 0: one of the best columns."""
    if T <= 0 or c < 0:
        for _ in range(20):
            j = _draw(g, _top(g), bc)
            if useo[orb[j]] < 5: break
        return j
    for _ in range(2):
        j = _draw(g, int(np.ceil(g[c] + T * np.log(1.0 - np.random.random()))), bc)
        if useo[orb[j]] < 5: c = j
    return c


@nb.njit(cache=True)
def _seed(s): np.random.seed(s)


@nb.njit(cache=True)
def _init(R, K, start, sg, g0, cnt, useo, sol, g, E, A):
    orb, off, pos, pc, lst, oc, olst, dv, bc = A
    for r in range(R):
        cnt[r] = 0; useo[r] = 0; g[r] = g0; E[r] = (sg > 0).sum()
        for i in range(K):
            c = start[i] if i < len(start) else _sample(g[r], 0.0, -1, useo[r], orb, bc)
            sol[r, i] = c; E[r] += _apply(c, 1, cnt[r], useo[r], g[r], sg, orb, off, pos, pc, lst, oc, olst, dv)


@nb.njit(cache=True)
def _steps(nst, K, T, sg, cnt, useo, sol, g, E, best, bsol, A):
    """nst heat-bath moves on one replica; returns (energy, best energy seen)"""
    orb, off, pos, pc, lst, oc, olst, dv, bc = A
    for _ in range(nst):
        j = int(np.random.random() * K); c = sol[j]
        E += _apply(c, -1, cnt, useo, g, sg, orb, off, pos, pc, lst, oc, olst, dv)
        c = _sample(g, T, c, useo, orb, bc); sol[j] = c
        E += _apply(c, 1, cnt, useo, g, sg, orb, off, pos, pc, lst, oc, olst, dv)
        if E < best: best = E; bsol[:] = sol
    return E, best


@nb.njit(cache=True)
def _chunk(sweeps, R, K, T, perm, best, bsol, target, qr, sg, cnt, useo, sol, g, E, A):
    """tempering sweeps, then quench one cold replica in the scratch slot R. Returns best mismatch seen."""
    b0 = best
    for s in range(sweeps):
        for t in range(R):
            r = perm[t]
            E[r], best = _steps(4 * K, K, T[t], sg, cnt[r], useo[r], sol[r], g[r], E[r], best, bsol, A)
            if best <= target: return best, best < b0
        for t in range(s & 1, R - 1, 2):
            d = (1 / T[t] - 1 / T[t + 1]) * (E[perm[t]] - E[perm[t + 1]])
            if d >= 0 or np.random.random() < np.exp(d): perm[t], perm[t + 1] = perm[t + 1], perm[t]
    r = perm[qr]; cnt[R] = cnt[r]; useo[R] = useo[r]; sol[R] = sol[r]; g[R] = g[r]; E[R] = E[r]; dummy = np.zeros(K, np.int64)
    while True:
        e = E[R]; E[R], _ = _steps(2 * K, K, 0.0, sg, cnt[R], useo[R], sol[R], g[R], E[R], -1, dummy, A)
        if E[R] == e: break
    return best, best < b0


class Tempering:
    def __init__(self, cols, sg, K, Tlo, Thi, R, start=()):
        self.c, self.K, self.R, self.sg = cols, K, R, sg.astype(np.int64); S = len(sg); M = cols.M
        self.T = Tlo * (Thi / Tlo) ** (np.arange(R) / (R - 1)); MB = (M + BLK - 1) // BLK * BLK
        pc, lst = _index(M, S, cols.off, cols.pos); oc, olst = _index(M, S, cols.oof, cols.ovs)
        self.A = (cols.orb, cols.off, cols.pos, pc, lst, oc, olst, np.zeros(L + 1, np.int64),
                  np.zeros(MB // BLK, np.int64))
        g0 = np.full(MB, -20000, np.int16); g0[:M] = np.rint(cols.price(sg.astype(float)))
        self.cnt = np.zeros((R + 1, S), np.int32); self.useo = np.zeros((R + 1, cols.orb.max() + 1), np.int32)
        self.sol = np.zeros((R + 1, K), np.int64); self.g = np.zeros((R + 1, MB), np.int16); self.E = np.zeros(R + 1, np.int64)
        idx = [self.find(o, p) for o, p in start]; start = np.array([i for i in idx if i >= 0], np.int64)
        _init(R, K, start, self.sg, g0, self.cnt, self.useo, self.sol, self.g, self.E, self.A)
        self.perm = np.arange(R); self.best = 10 ** 6; self.bsol = np.zeros(K, np.int64); self.q = 0

    def find(self, o, p):
        i = np.flatnonzero(self.c.orb == o)
        if len(i) == 0: return -1
        j = i[np.abs(self.c.ph[i] - p).argmin()]
        return j if abs(self.c.ph[j] - p) < 1e-5 else -1

    def plan(self, ids):
        return [(int(self.c.orb[i]), float(self.c.ph[i])) for i in ids]

    def run(self, sweeps, target):
        """returns the complete fleets to be scored: a new best (if any) and a quenched cold replica"""
        self.best, imp = _chunk(sweeps, self.R, self.K, self.T, self.perm, self.best, self.bsol, target,
                                self.q % (self.R // 2), self.sg, self.cnt, self.useo, self.sol, self.g, self.E, self.A)
        self.q += 1; out = []
        if imp: out.append((int(self.best), self.plan(self.bsol)))
        if self.best > target:
            e = int(self.E[self.R]); out.append((e, self.plan(self.sol[self.R])))
            if e < self.best: self.best = e; self.bsol[:] = self.sol[self.R]
        return out


# --------------------------------------------------------------------------- worker
def worker(wid, seed, args, K, target, poolfile, sg, t_end, q, stop, elite):
    udp = load_official(args.official); z = np.load(poolfile); rng = np.random.default_rng(seed)
    pools = [Columns(*(z[f"{t}_{k}"] for k in Columns.KEYS)) for t in ("tight", "wide")]
    _seed(int(rng.integers(2 ** 31))); run = 0

    def segment(pool, Tlo, Thi, secs, start, name):
        pt = Tempering(pool, sg, K, Tlo, Thi, 8, start); t_stop = min(t_end, time.time() + secs)
        while time.time() < t_stop and not stop.is_set():
            for e, plan in pt.run(args.sweeps, target):
                obj, num, mse = udp.fitness(build_chromosome(udp, plan), postprocess=True)     # official score
                assert int(num) == K
                q.put((time.time(), K, wid, name, e, float(mse), float(obj[0]), plan))
                if mse <= udp.mse_thresh: stop.set()
        return pt.best, pt.plan(pt.bsol)

    while time.time() < t_end and not stop.is_set():
        run += 1
        e, plan = segment(pools[0], 0.35, 1.05, args.fresh, (), f"fresh{run}")
        if time.time() < t_end and not stop.is_set():            # polish with the wide column pool
            e, plan = segment(pools[1], 0.33, 0.85, args.polish, plan, f"polish{run}")
        with elite.get_lock():
            better = e < elite.value
            if better: elite.value = e
        print(f"    worker {wid} K={K} run {run}: {e} mismatches (best so far {elite.value})", flush=True)
    q.put(None)


# --------------------------------------------------------------------------- driver
def main():
    ap = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("--official", default="official", help="folder with lta_udp.py and data/spoc4/cmc/")
    ap.add_argument("--out", default="results"); ap.add_argument("--time", type=float, default=1800, help="seconds")
    ap.add_argument("--workers", type=int, default=os.cpu_count()); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--k-start", type=int, default=32); ap.add_argument("--k-min", type=int, default=27)
    ap.add_argument("--rc-tight", type=float, default=2.0); ap.add_argument("--rc-wide", type=float, default=4.0)
    ap.add_argument("--fresh", type=float, default=200); ap.add_argument("--polish", type=float, default=50)
    ap.add_argument("--sweeps", type=int, default=60, help="tempering sweeps between scored candidates")
    args = ap.parse_args(); os.makedirs(args.out, exist_ok=True); t0 = time.time()
    udp = load_official(args.official); n = len(udp.t); target = int(np.floor(udp.mse_thresh * n))
    sg = np.zeros(n + 2 * PAD, np.int64); sg[PAD:PAD + n] = np.where(udp.target_signal > 0, 1, -1)
    print(f"samples {n}, ON {int((sg > 0).sum())}, feasible iff mismatches <= {target}")
    cols = Columns.enumerate(udp, sg, 10); print(f"columns kept {cols.M}  t={time.time() - t0:.1f}s", flush=True)
    lp = CoverLP(cols, sg); ctx = mp.get_context("spawn"); ev = 0; best = None
    f = open(os.path.join(args.out, "evaluations.csv"), "w", newline=""); wr = csv.writer(f)
    wr.writerow(["evaluation", "elapsed_s", "spacecraft", "worker", "phase_of_search", "mismatched_samples",
                 "official_mse", "official_score", "feasible", "solution_orbit:phase"])
    for K in range(args.k_start, args.k_min - 1, -1):
        left = args.time - (time.time() - t0)
        if left < 5: break
        lb, rc = lp.solve(K); pf = os.path.join(args.out, f"_pool_{K}.npz")
        tight, wide = cols.subset(np.flatnonzero(rc <= args.rc_tight)), cols.subset(np.flatnonzero(rc <= args.rc_wide))
        np.savez(pf, **{f"tight_{k}": v for k, v in tight.dump().items()}, **{f"wide_{k}": v for k, v in wide.dump().items()})
        print(f"K={K}: LP bound {lb:.2f} mismatches, pools {tight.M}/{wide.M}  t={time.time() - t0:.1f}s", flush=True)
        q, stop, elite = ctx.Queue(), ctx.Event(), ctx.Value("i", 10 ** 6); t_end = t0 + args.time
        ps = [ctx.Process(target=worker, args=(w, args.seed * 1000 + K * 50 + w, args, K, target, pf, sg, t_end, q, stop, elite))
              for w in range(args.workers)]
        [p.start() for p in ps]; done = 0; found = None; low = 10 ** 6
        while done < len(ps):
            try: r = q.get(timeout=5)
            except queue.Empty:
                if not any(p.is_alive() for p in ps): break
                continue
            if r is None: done += 1; continue
            t, k, w, name, e, mse, obj, plan = r; ev += 1; feas = mse <= udp.mse_thresh
            wr.writerow([ev, f"{t - t0:.3f}", k, w, name, e, f"{mse:.8f}", f"{obj:.6f}", int(feas),
                         " ".join(f"{o}:{p:.9f}" for o, p in plan)])
            if e < low: low = e; print(f"  t={t - t0:7.1f}s K={K} mismatches {e} mse {mse:.5f} score {obj:.3f}", flush=True)
            if feas and (found is None or e < found[0]): found = (e, plan, t - t0, mse)
        [p.join() for p in ps]; f.flush(); os.remove(pf)
        if not found: print(f"K={K}: no feasible fleet within the time budget (best {low})"); break
        best = (K, *found); x = build_chromosome(udp, found[1]); obj, num, mse = udp.fitness(x, postprocess=True)
        np.save(os.path.join(args.out, "best_x.npy"), x)
        json.dump(dict(score=float(obj[0]), spacecraft=int(num), mse=float(mse), found_at_s=found[2],
                       orbit_phase=found[1], decision_vector=x.tolist()), open(os.path.join(args.out, "best_solution.json"), "w"))
        print(f"*** feasible: score {obj[0]}  mse {mse:.6f}  at t={found[2]:.1f}s", flush=True)
    f.close(); print(f"done: best {best[0] if best else None}, {ev} scored fleets, {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
