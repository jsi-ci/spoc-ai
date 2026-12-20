"""Optimization algorithm for SpOC-2 "Quantum Communications Constellations".

Archive-based search in orbit-phase coordinates.  See APPROACH.md for the reasoning.
A design row is X[17] = a1,e1,i1,w1,eta1, a2,e2,i2,w2,eta2, S1,P1,F1, S2,P2,F2, share
(share = fraction of the budget J2 given to constellation 1; the 4 rovers are chosen exactly by the kernel).
A "half" is one constellation: H[7] = a,e,i,w,S,P,F.
"""
import csv
import os
import pickle
import time
import numpy as np
from qcc_eval import Evaluator, J2 as cost2, LB, UB, TWOPI, RP, NE, NM

YR = 365.25 * 1440.0
XKE = 60.0 / np.sqrt(6378.135 ** 3 / 398600.8)
KJ2 = 0.001082616
WR = (7.29e-5 * 365.25 * 86400) % TWOPI          # rotation of the planet between two epochs (mod 1 turn)
REF = (1.2, 1.4)
NTMAX = 140                                      # eta = 1000 for both constellations -> J2 = N/100
DMIN = 50.5                                      # km, safety margin on the 50 km constraint


# ---------------------------------------------------------------- orbit-phase coordinates ------
def rates(a, e, i):
    """J2-secular draconic phase rate and node rate in rad/yr (accurate enough to steer moves)."""
    n0 = np.sqrt(398600441800000.0 / a ** 3 / 6378137.0 ** 3) * 60.0
    c = np.cos(i); c2 = c * c; om = 1 - e * e; rt = np.sqrt(om)
    ak = (XKE / n0) ** (2 / 3); d1 = .75 * KJ2 * (3 * c2 - 1) / (rt * om); de = d1 / ak ** 2
    ad = ak * (1 - de * de - de * (1 / 3 + 134 * de * de / 81)); de = d1 / ad ** 2
    n = n0 / (1 + de); ao = (XKE / n) ** (2 / 3); pin = 1 / (ao * om) ** 2
    t1 = 1.5 * KJ2 * pin * n; t2 = .5 * t1 * KJ2 * pin; c4 = c2 * c2
    md = n + .5 * t1 * rt * (3 * c2 - 1) + .0625 * t2 * rt * (13 - 78 * c2 + 137 * c4)
    ar = -.5 * t1 * (1 - 5 * c2) + .0625 * t2 * (7 - 114 * c2 + 395 * c4)
    return (md + ar) * YR, (-t1 * c + .5 * t2 * (4 - 19 * c2) * c) * YR


def solve_a(a, e, i, target):
    for _ in range(3):
        r, _n = rates(a, e, i)
        a = a - (r - target) / (-1.5 * r / a)
    return a


def rand_half(rng, n, deep, Nmax, N=None):
    H = np.zeros((n, 7)); o = 5 if deep else 0
    H[:, :4] = LB[o:o + 4] + (UB[o:o + 4] - LB[o:o + 4]) * rng.random((n, 4)); H[:, 1] *= rng.random(n)
    sp = np.array([(S, P) for S in range(4, 11) for P in range(2, 11) if S * P <= Nmax])
    H[:, 4:6] = sp[rng.integers(0, len(sp), n)]
    H[:, 6] = np.floor(rng.random(n) * np.minimum(H[:, 5], 10))
    return H


def resonant_half(rng, n, deep, Nmax):
    """Random constellations whose pattern, sampled once a year, is nearly fixed relative to the rovers:
    (node drift - planet rotation) = small (mod 2pi/P), and longitude drift = small (mod 2pi/S)."""
    H = rand_half(rng, n, deep, Nmax); S, P, F = H[:, 4], H[:, 5], H[:, 6]
    a = rng.uniform(2.3, 3.5, n) if deep else rng.uniform(1.3, 1.8, n)
    tilt = rng.uniform(.25, 1.05, n); i = np.where(rng.random(n) < .5, np.pi - tilt, tilt)
    db = np.radians(rng.uniform(-25, 25, n) * 10 ** rng.uniform(-1, 0, n))
    dl = np.radians(rng.standard_normal(n) * 4 * 10 ** rng.uniform(-1.3, .3, n))
    _, b0 = rates(a, H[:, 1], i)
    m = np.round((b0 - WR - db) * P / TWOPI); bt = WR + db + TWOPI * m / P
    for _ in range(4):
        _, b = rates(a, H[:, 1], i)
        i = np.arccos(np.clip(np.cos(i) * bt / np.where(np.abs(b) < 1e-9, 1e-9, b), -1, 1))
    da = np.sign(np.cos(i)) * (dl - db); per = TWOPI / S
    al, _ = rates(a, H[:, 1], i); t0 = da + TWOPI * F * m / (P * S)
    a2 = solve_a(a, H[:, 1], i, t0 + per * np.round((al - t0) / per))
    ok = np.isfinite(a2) & (a2 > (2. if deep else 1.06)) & (a2 < (3.5 if deep else 1.8)) & (np.minimum(i, np.pi - i) > .1)
    H[:, 0] = np.where(ok, a2, H[:, 0]); H[:, 2] = np.where(ok, i, H[:, 2])
    return H


def mutate_half(rng, H, deep, scale, pstruct=.05):
    """1-3 random moves per row: phase rate (pivoting at mid-mission), phase-rate alias (same yearly pattern at another
    altitude), inclination / eccentricity at constant phase rate, phase, altitude at constant node and phase rate."""
    n = len(H); Y = H.copy(); S = H[:, 4]
    a, e, i, w = (H[:, k].copy() for k in range(4))
    nm = 1 + (rng.random(n) < .4) + (rng.random(n) < .2)
    lo, hi, em = (2., 3.5, .1) if deep else (1.06, 1.8, .02)
    for rep in range(3):
        s = scale * 10 ** rng.uniform(-2.5, 0, n); g = rng.standard_normal(n) * s
        kind = rng.integers(0, 7, n); kind[rep >= nm] = 99
        if not (kind < 7).any():
            break
        al, _ = rates(a, e, i); tgt = np.where(kind == 0, al + g * .6, al)
        big = np.round(rng.standard_normal(n) * 10 ** rng.uniform(0, 3, n) * np.minimum(1, scale * 2))
        tgt = np.where(kind == 1, al + TWOPI / S * big, tgt)
        i2 = np.where(kind == 2, i + g * .3, i); e2 = np.where(kind == 3, e + g * em * .5, e)
        w2 = np.where((kind == 4) | (kind == 5), w + g, np.where(kind == 0, w - g * 3.3, w))
        a6 = a * np.exp(g * .15)
        i2 = np.where(kind == 6, np.arccos(np.clip(np.cos(i) * (a6 / a) ** 3.5, -1, 1)), i2)
        al6, _ = rates(a6, e, i2); tgt = np.where(kind == 6, al + TWOPI / S * np.round((al6 - al) * S / TWOPI), tgt)
        e2 = np.abs(e2); e2 = np.where(e2 > em, 2 * em - e2, e2).clip(0, em)
        i2 = np.abs(i2); i2 = np.where(i2 > np.pi, TWOPI - i2, i2)
        ch = (kind <= 3) | (kind == 6)
        a2 = np.where(ch, solve_a(np.where(kind == 6, a6, a), e2, i2, tgt), a)
        ok = (a2 >= lo) & (a2 <= hi) & np.isfinite(a2) & (kind < 7)
        a = np.where(ok, a2, a); e = np.where(ok, e2, e); i = np.where(ok, i2, i); w = np.where(ok, np.mod(w2, TWOPI), w)
    Y[:, 0] = a; Y[:, 1] = e; Y[:, 2] = i; Y[:, 3] = w
    q = np.nonzero(rng.random(n) < pstruct)[0]
    if len(q):
        col = rng.choice([4, 5, 6], len(q)); Y[q, col] += rng.choice([-1, 1], len(q))
        Y[:, 4] = Y[:, 4].clip(4, 10); Y[:, 5] = Y[:, 5].clip(2, 10); Y[:, 6] = np.mod(Y[:, 6], np.minimum(Y[:, 5], 10))
    return Y


# ---------------------------------------------------------------- designs ----------------------
def halves(X):
    return np.c_[X[:, 0:4], X[:, 10:13]], np.c_[X[:, 5:9], X[:, 13:16]]


def join(H1, H2, eta1=1000., eta2=1000.):
    X = np.zeros((len(H1), 17)); X[:, 0:4] = H1[:, :4]; X[:, 4] = eta1; X[:, 5:9] = H2[:, :4]; X[:, 9] = eta2
    X[:, 10:13] = H1[:, 4:]; X[:, 13:16] = H2[:, 4:]; X[:, 16] = .5
    return X


def nsat(X):
    return (X[:, 10] * X[:, 11] + X[:, 13] * X[:, 14]).astype(int)


def set_eta(X, C):
    """eta1, eta2 from the share X[:,16] of the total budget C = 1e5*J2"""
    N1, N2 = X[:, 10] * X[:, 11], X[:, 13] * X[:, 14]
    e1 = np.clip(X[:, 16] * C / N1, 1, 1000); e2 = np.clip((C - N1 * e1) / N2, 1, 1000)
    X[:, 4] = np.clip((C - N2 * e2) / N1, 1, 1000); X[:, 9] = e2


def hv_points(P, ref=REF):
    P = np.asarray(P); P = P[(P[:, 0] < ref[0]) & (P[:, 1] < ref[1])]; P = P[np.argsort(P[:, 1], kind="stable")]
    hv, best = 0., ref[0]
    for j, c in P:
        if j < best:
            hv += (best - j) * (ref[1] - c); best = j
    return hv * 1e4


def best_subset(P, K=100):
    """Exact max-hypervolume subset of at most K points (P: non-dominated, sorted by increasing J2)."""
    n = len(P)
    if n <= K:
        return np.arange(n)
    j, c = P[:, 0], P[:, 1]
    V = (REF[0] - j) * (REF[1] - c); G = np.full((n, n), -np.inf); bt = []
    for i in range(n):
        G[i, i + 1:] = (j[i] - j[i + 1:]) * (REF[1] - c[i + 1:])
    for _ in range(K - 1):
        M = V[:, None] + G; a = M.argmax(0); W = M.max(0); better = W > V
        bt.append(np.where(better, a, -1)); V = np.where(better, W, V)
    k = int(V.argmax()); out = [k]
    for b in bt[::-1]:
        if b[k] >= 0:
            k = int(b[k]); out.append(k)
    return np.array(out[::-1])


def nondominated(P):
    keep, b = [], 9.
    for k in np.lexsort((P[:, 0], P[:, 1])):
        if P[k, 0] < b - 1e-12 and P[k, 0] < REF[0] and P[k, 1] < REF[1]:
            keep.append(k); b = P[k, 0]
    return np.array(keep, int)


# ---------------------------------------------------------------- archive and logging ----------
class Log:
    """CSV log: one row per design accepted into an archive + one row per batch of evaluations."""
    COL = ["worker", "n_exact_evals", "elapsed_s", "stage", "J1", "J2", "a1", "e1", "i1", "w1", "eta1", "a2", "e2", "i2", "w2", "eta2",
           "S1", "P1", "F1", "S2", "P2", "F2"]

    def __init__(self, folder, worker, t0):
        self.t0, self.w = t0, worker
        os.makedirs(folder, exist_ok=True)
        self.fa = open(f"{folder}/accepted_w{worker}.csv", "a", newline=""); self.a = csv.writer(self.fa)
        self.fb = open(f"{folder}/batches_w{worker}.csv", "a", newline=""); self.b = csv.writer(self.fb)
        if self.fa.tell() == 0: self.a.writerow(self.COL)
        if self.fb.tell() == 0: self.b.writerow(["worker", "elapsed_s", "stage", "screened_halves", "screened_pairs", "exact_evals", "accepted", "archive_hypervolume"])
        self.n = 0

    def accepted(self, stage, j, x):
        self.a.writerow([self.w, self.n, f"{time.time() - self.t0:.3f}", stage, f"{j:.8f}", f"{cost2(x)[0]:.8f}",
                         *(f"{v:.17g}" for v in x[:10]), *(int(v) for v in x[10:16])])

    def batch(self, stage, halves_, pairs, exact, acc, hv):
        self.b.writerow([self.w, f"{time.time() - self.t0:.3f}", stage, halves_, pairs, exact, acc, f"{hv:.3f}"]); self.fb.flush(); self.fa.flush()


class Archive:
    """Best K distinct designs per bin.  Bin = number of satellites (eta = 1000) or budget level."""

    def __init__(self, nbins, K=10, margin=.003):
        self.b = [[] for _ in range(nbins)]; self.K = K; self.margin = margin

    def front(self):
        return np.minimum.accumulate([L[0][0] if L else 9. for L in self.b])

    def thr(self):
        f = self.front(); w = np.array([L[-1][0] if len(L) >= self.K else 9. for L in self.b])
        return np.minimum(f + self.margin, w)

    def add(self, bins, J, X, log=None, stage=""):
        k = 0
        for n, j, x in zip(bins, J, X):
            L = self.b[n]
            if len(L) >= self.K and j >= L[-1][0]:
                continue
            same = [q for q, (_, y) in enumerate(L) if np.array_equal(y[10:16], x[10:16])
                    and np.all(np.abs(y[[0, 2, 5, 7]] - x[[0, 2, 5, 7]]) < [.01, .03, .01, .03])]
            if same:
                if j >= L[same[0]][0] - 1e-9:
                    continue
                for q in same[::-1]:
                    L.pop(q)
            L.append((float(j), x[:17].copy())); L.sort(key=lambda t: t[0]); del L[self.K:]; k += 1
            if log: log.accepted(stage, j, x)
        return k

    def arr(self):
        r = [(n, j, x) for n, L in enumerate(self.b) for j, x in L]
        return np.array([q[0] for q in r]), np.array([q[1] for q in r]), np.array([q[2] for q in r])

    def hv(self):
        f = self.front(); return sum(max(0, 1.2 - f[n]) * .01 for n in range(16, NTMAX)) * 1e4


# ---------------------------------------------------------------- search operators -------------
def anneal(E, X, C, rng, tmax, T0, T1, s0, s1, log=None, eta_move=False, pstruct=0., iters=None):
    """Independent annealing chains on complete designs with the exact objective at fixed budget C."""
    C = np.broadcast_to(np.asarray(C, float), (len(X),)).copy(); X = X.copy(); n = len(X); rows = np.arange(n)
    set_eta(X, C); J, _, _, Q = E(X, 1, False, "local"); B, BJ = X.copy(), J.copy(); t0 = time.time(); it = 0; ne = n
    while (f := (time.time() - t0) / tmax) < 1:
        T = T0 * (T1 / T0) ** f; s = s0 * (s1 / s0) ** f
        Y = X.copy(); which = rng.random(n); H1, H2 = halves(Y); sc = np.full(n, s)
        m1 = mutate_half(rng, H1, False, sc, pstruct); m2 = mutate_half(rng, H2, True, sc, pstruct)
        u1 = (which < .55) if not eta_move else (which < .5); u2 = (which > .45) & (which < (.9 if eta_move else 2))
        Y[u1, :4] = m1[u1, :4]; Y[u1, 10:13] = m1[u1, 4:]; Y[u2, 5:9] = m2[u2, :4]; Y[u2, 13:16] = m2[u2, 4:]
        if eta_move:
            q = which > .85; Y[q, 16] = np.clip(Y[q, 16] + rng.standard_normal(q.sum()) * s * 10 ** rng.uniform(-2, 0, q.sum()), 0, 1)
            over = nsat(Y) > C; Y[over] = X[over]
        set_eta(Y, C)
        if it % 25 == 24:                                   # re-optimise the rover quadruple
            JY, _, _, QY = E(Y, 1, False, "local")
        else:
            JY = E.fixed(Y, Q); QY = Q
        ne += n; it += 1
        q = np.nonzero(JY - J < -T * np.log(rng.random(n)))[0]
        if len(q):
            q = q[E.dmin(Y[q]) >= DMIN]; X[q] = Y[q]; J[q] = JY[q]
            if QY is not Q: Q = Q.copy(); Q[q] = QY[q]
            b = q[J[q] < BJ[q]]; B[b] = X[b]; BJ[b] = J[b]
    BJ, _ = E(B, 1, False); ok = E.dmin(B) >= DMIN; BJ = np.where(ok, BJ, 9.)
    if log: log.n += ne
    return B, BJ, ne


def learn_unreached(E, X, nmax=300):
    """Stand-in cost of pairs without a two-link path, learnt from the three-link paths of good designs."""
    s = np.zeros((NE, NM, E.nr)); c = np.zeros_like(s)
    for x in X[:nmax]:
        t = E.costs(x, 1)[2]; t0 = E.costs(x, 0)[2]; u = (t0 > 69) & (t < 69); s += np.where(u, t, 0); c += u
    g = s.sum() / max(1, c.sum()); E.set_unreached(np.clip((s + 3 * g) / (c + 3) - .5, 20, 40))


def block_search(E, A, rng, tmax, log, nb=160, ncand=16000, frand=.15, slack=1.2e-3, maxexact=5000):
    """Screen new/mutated halves against many partner halves of the archive; verify hits exactly (eta = 1000)."""
    t0 = time.time(); it = 0; st = [0, 0, 0, 0]
    while time.time() - t0 < tmax:
        deep = it % 2 == 0; it += 1
        nt, J, X = A.arr(); f = A.front(); w = np.exp(-(J - f[nt]) / .0015) + .01; w /= w.sum()
        sel = rng.choice(len(X), min(nb, len(X)), replace=False, p=w)
        Hb = halves(X[sel])[0 if deep else 1]; Hb = Hb[np.unique(np.round(Hb, 9), axis=0, return_index=True)[1]]
        LBs = E.half_tables(Hb, not deep); Nb = (Hb[:, 4] * Hb[:, 5]).astype(int)
        nr = int(ncand * frand); k = rng.choice(len(X), ncand - nr, p=w)
        C = np.concatenate([resonant_half(rng, nr, deep, 100),
                            mutate_half(rng, halves(X[k])[1 if deep else 0], deep, 10 ** rng.uniform(-1.5, .5, ncand - nr))])
        thr = A.thr(); h, hj, hq = E.screen(C, deep, LBs, Nb, np.repeat(thr[None], len(Nb), 0) + slack, quads=True)
        nh, acc = 0, 0
        if len(h):
            n2 = (C[h[:, 0], 4] * C[h[:, 0], 5]).astype(int) + Nb[h[:, 1]]; o = np.argsort(hj - thr[n2])[:maxexact]
            h, hq, n2 = h[o], hq[o], n2[o]; nh = len(h)
            Y = join(Hb[h[:, 1]], C[h[:, 0]]) if deep else join(C[h[:, 0]], Hb[h[:, 1]])
            JY = E.fixed(Y, hq); log.n += nh
            g = np.nonzero(JY < thr[n2])[0]
            if len(g):
                g = g[np.argsort(JY[g])]; g = g[E.dmin(Y[g]) >= DMIN]; acc = A.add(n2[g], JY[g], Y[g], log, "block")
        for q, v in enumerate((len(C), len(C) * len(Nb), nh, acc)): st[q] += v
    log.batch("block", *st, A.hv()); return st


def refine(E, A, rng, tmax, log, top=6e-4, chains=400):
    """Joint annealing of both halves of near-front designs."""
    nt, J, X = A.arr(); q = np.nonzero(J < A.front()[nt] + top)[0]
    q = np.concatenate([q] * int(np.ceil(chains / len(q))))[:max(chains, len(q))]
    T0 = 10 ** rng.uniform(-4.3, -3.2); s0 = 10 ** rng.uniform(-1.3, -.2)
    B, BJ, ne = anneal(E, X[q], nt[q] * 1000., rng, tmax, T0, T0 / 100, s0, s0 / 12, log)
    o = np.argsort(BJ); acc = A.add(nt[q][o], BJ[o], B[o], log, "refine"); log.batch("refine", 0, 0, ne, acc, A.hv()); return acc


def seed_archive(E, A, rng, log, n=60000):
    X = join(resonant_half(rng, n, False, 70), resonant_half(rng, n, True, 70)); J, _ = E(X, 1, False); log.n += n
    g = np.argsort(J)[:15000]; g = g[E.dmin(X[g]) >= DMIN]; nt = nsat(X[g]); acc = A.add(nt, J[g], X[g], log, "seed")
    log.batch("seed", 0, 0, n, acc, A.hv())


# ---------------------------------------------------------------- low-budget end ---------------
NL = 60
LEV = .185 * ((np.arange(NL) + .6) / NL) ** 2             # budget levels J2 of the low-cost archive
SHARE = np.array([0, .1, .2, .3, .4, .45, .5, .55, .6, .7, .8, .9, 1.])


def best_split(E, X, C):
    n = len(X); Y = np.repeat(X, len(SHARE), 0); Y[:, 16] = np.tile(SHARE, n); CC = np.repeat(np.broadcast_to(C, (n,)), len(SHARE))
    set_eta(Y, CC); J, _ = E(Y, 1, False); J[cost2(Y) * 1e5 > CC * (1 + 1e-9)] = 9
    J = J.reshape(n, -1); k = J.argmin(1); return Y.reshape(n, len(SHARE), -1)[np.arange(n), k], J[np.arange(n), k]


def sweep(E, L, X, log):
    for l, c in enumerate(LEV):
        Y, J = best_split(E, X, c * 1e5); log.n += len(X) * len(SHARE); g = np.argsort(J)[:40]; g = g[J[g] < 8]
        if len(g): g = g[E.dmin(Y[g]) >= DMIN]; L.add([l] * len(g), J[g], Y[g], log, "low")


def low_hv(L):
    return hv_points(np.c_[L.front(), LEV], (1.2, .16))


def low_round(E, L, rng, log, tfresh=8, tpool=14):
    Xn = []
    for _ in range(4):
        c = rng.choice(LEV[4:]); Nm = int(rng.choice([8, 8, 10, 12, 16]))
        X = join(resonant_half(rng, 25000, False, Nm), resonant_half(rng, 25000, True, Nm)); X[:, 16] = rng.choice([0, 0, .25, .5, .5, .75, 1, 1], len(X))
        set_eta(X, c * 1e5); X = X[cost2(X) <= c * 1.00001]
        if len(X): J, _ = E(X, 1, False); log.n += len(X); Xn.append(X[np.argsort(J)[:60]])
    A = np.concatenate(Xn) if Xn else np.zeros((0, 17)); lv = rng.integers(4, NL, len(A)); bl, bx = [], []
    for l in range(NL):
        for _, x in L.b[l]: bl.append(l); bx.append(x)
        for d in (-3, -2, -1, 1, 2, 3):
            if 0 <= l + d < NL and L.b[l + d]: bl.append(l); bx.append(L.b[l + d][rng.integers(min(4, len(L.b[l + d])))][1])
    out = []
    for Z, z, T, a, b, s0 in ((A, lv, tfresh, 2e-3, 1e-4, .7), (np.array(bx), np.array(bl, int), tpool, 10 ** rng.uniform(-4.3, -2.8), None, 10 ** rng.uniform(-1, -.2))):
        if not len(Z): continue
        ok = nsat(Z) <= LEV[z] * 1e5; Z, z = Z[ok], z[ok]
        if not len(Z): continue
        B, BJ, ne = anneal(E, Z, LEV[z] * 1e5, rng, T, a, b or a / 100, s0, s0 / 12, log, eta_move=True, pstruct=.01)
        o = np.argsort(BJ); L.add(z[o], BJ[o], B[o], log, "low"); out.append(B[o][:30])
    sweep(E, L, np.concatenate([[b[0][1] for b in L.b if b]] + out), log); log.batch("low", 0, 0, log.n, 0, low_hv(L))


def save(obj, f):
    with open(f + ".tmp", "wb") as h: pickle.dump(obj, h)
    os.replace(f + ".tmp", f)
