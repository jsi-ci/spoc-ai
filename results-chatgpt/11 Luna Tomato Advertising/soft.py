"""Refine graph neighborhoods with the two adjacent half-ramp pulses per column."""

import time, sys
from pathlib import Path
import numpy as np
from math import tau, pi
from scipy import sparse
from patterns import matrix
from search import Pack, ptr, c_int, c_double
import ctypes as ct


def ramps(r, ph, y, step, f):
    """Return original phases and adjacent transitions plus sparse signal columns in half units."""
    n = len(y)
    q = np.arange(-5, n + 6)
    phases = np.tile(ph, (3, 1))
    eps = 1e-6 / step
    for j in np.unique(r[:, 0]):
        ids = np.where(r[:, 0] == j)[0]
        P = 1 / (step * f[j])
        cut = (-((q - 0.5 * eps) / P) % 1) * tau
        if j >= 188:
            b = ((q - 0.5 * eps) / P - pi) % 1
            cut = np.r_[cut, (b[:, None] + np.arange(7)).ravel()]
        cut = np.sort(cut[(cut >= 0) & (cut < tau)])
        i = np.searchsorted(cut, ph[ids])
        for u in (1, 2):
            ii = i + u - 2
            good = (ii >= 0) & (ii < len(cut))
            phases[u, ids[good]] = cut[ii[good]]
    P = 1 / (step * f[r[:, 0]])
    rr = np.tile(r[:, 0], 3)
    ar = np.tile(P, 3)
    ph = phases.ravel()
    # Sparse rasterization of the windows. The official evaluator verifies
    # every decoded fleet independently.
    ii = []
    jj = []
    dd = []
    for z, valid in [((-ph / tau) % 1, rr >= 0), ((ph + pi) % 1, rr >= 188)]:
        cycles = np.ceil((n + 11) / ar).astype(int) * valid
        j = np.repeat(np.arange(len(ar)), cycles)
        t = np.arange(len(j)) - np.repeat(cycles.cumsum() - cycles, cycles)
        centers = (((z[j] + 6 / ar[j]) % 1) + t) * ar[j] - 6
        left = centers - 5
        samples = np.floor(left).astype(int)[:, None] + np.arange(12)
        d = ((samples - left[:, None]) / eps).clip(0, 1) - (
            (samples - left[:, None] - 10) / eps
        ).clip(0, 1)
        w, h = np.where((samples >= 0) & (samples < n) & (d > 0.01))
        ii.append(samples[w, h])
        jj.append(j[w])
        dd.append(d[w, h])
    M = sparse.csr_matrix(
        (np.concatenate(dd), (np.concatenate(ii), np.concatenate(jj))), shape=(n, len(ph))
    )
    M.data = np.rint(M.data.clip(0, 1) * 2).astype(np.int8)
    M.eliminate_zeros()
    return ph, M


class SmoothPack(Pack):
    """Graph objective includes LP regularization and pairwise pulse interactions."""

    def __init__(self, r, y, prices, ids, angles, signal):
        self.lib = ct.CDLL(str(Path("softpack.so").resolve()))
        self.lib.make2.argtypes = [c_int, c_int, ptr, ptr, ptr, ptr, ptr, ptr]
        self.lib.make2.restype = ptr
        self.lib.run.argtypes = [ptr, c_int, c_int, c_int, c_double, c_double, ptr, c_int, ptr]
        self.lib.run.restype = c_int
        self.lib.drop.argtypes = [ptr]
        self.lib.drop.restype = None
        self.ix = ids
        self.ids = np.full(3 * len(r), -1, np.int32)
        self.ids[ids] = np.arange(len(ids))
        self.r = np.ascontiguousarray(r[ids % len(r)], np.int16)
        self.costs = np.ascontiguousarray(prices, float)
        self.phases = angles
        gain = signal.T @ (4 * y.astype(float)) - np.asarray(signal.power(2).sum(0)).ravel()
        self.r[:, 1] = np.rint(gain).astype(np.int16)
        self.ptr = self.lib.make2(
            len(ids),
            len(y),
            self.r.ctypes.data,
            y.ctypes.data,
            self.costs.ctypes.data,
            signal.indptr.ctypes.data,
            signal.indices.ctypes.data,
            signal.data.ctypes.data,
        )


def refine(k, source, seed, out, nrep=50, steps=40000):
    z = dict(np.load("constants.npz"))
    y = z["y"]
    db = np.load("cols.npz")
    r, p = db["r"], db["p"]
    c = np.load("lp%d.npz" % k)["rc"]
    rng = np.random.default_rng(seed)
    hit = np.flatnonzero(c < 6)
    M = matrix(r[hit], len(y)).T.astype(np.float32).tocsr()
    code = np.full(len(r), -1, int)
    code[hit] = np.arange(len(hit))
    elite = []

    def record(v, idx):
        ni = set(idx % len(r))
        for j, (q, ix) in enumerate(elite):
            if len(ni.intersection(ix % len(r))) > k * 0.85:
                if v > q:
                    elite[j] = (v, idx)
                break
        else:
            elite.append((v, idx))
        elite.sort(key=lambda t: -t[0])
        del elite[15:]

    for fname, row in source:
        _, _, b, t, v, *idx = Path(fname).read_text().splitlines()[int(row)].split()
        idx = np.array(idx, int)
        assert len(idx) == k
        record(float(v) + float(b) * sum(c[idx]) - 0.1 * sum(c[idx]), idx)
    tic = time.perf_counter()
    with open(out, "x") as stream:
        for i in range(nrep):
            opt = elite[int(len(elite) * rng.random() ** 3)][1]
            alt = elite[int(len(elite) * rng.random() ** 1.5)][1]
            if i % 6 == 0:
                size = int(rng.uniform(850, 2800))
                near = opt % len(r)
                near = near[code[near] >= 0]
                overlap = M @ M[code[near]].T.toarray()
                conflict = np.maximum(0, (overlap.sum(1) - overlap.max(1)) * 0.08)
                close = np.maximum(0.0, (overlap.max(1) - 20) * 0.13)
                priority = c.copy()
                priority[hit] += (
                    conflict * rng.random() ** 0.7
                    - rng.uniform(0.25, 1.9) * close
                    + rng.normal(0, 0.35, len(hit))
                )
                ix = np.union1d(
                    np.argsort(priority)[:size], np.concatenate([e[1] for e in elite]) % len(r)
                )
                angles, S = ramps(r[ix], p[ix], **z)
                ids = (ix[None, :] + np.arange(3)[:, None] * len(r)).ravel()
                val = S.T @ (y * 2.0 - 1) * 0.5
                penalty = np.tile(c[ix], 3) + (np.tile(r[ix, 1], 3) - val) * 0.75
                a = SmoothPack(r, y, penalty, ids, angles, S)
            b = float(rng.uniform(0.04, 0.31))
            temp = float(rng.uniform(0.35, 2.1))
            s = int(rng.integers(1 << 30))
            x = opt.copy()
            if i % 6 == 1:
                x = np.intersect1d(opt, alt)
            elif i % 6 == 2:
                x = alt.copy()
            rng.shuffle(x)
            x = x[: int(rng.integers(15, k + 5))]
            v, ind = a.run(s, k, steps, b, temp, x)
            quality = v + (b - 0.08) * sum(penalty[a.ids[ind]])
            record(quality, ind)
            print(i, s, b, temp, v, *ind, file=stream, flush=True)
            print(
                i,
                round(time.perf_counter() - tic, 2),
                round(quality, 2),
                round(elite[0][0], 2),
                len(elite),
                flush=True,
            )


if __name__ == "__main__":
    k, seed, nrep, steps = map(int, sys.argv[1:5])
    refine(k, [x.split(":") for x in sys.argv[6:]], seed, sys.argv[5], nrep, steps)


def decode_soft(ledger, files):
    from evaluate import Polish

    pol = Polish(ledger.udp)
    z = dict(np.load("constants.npz"))
    db = np.load("cols.npz")
    r, p = db["r"], db["p"]
    lines = [
        (Path(f).stem, line.split()) for f in files for line in Path(f).read_text().splitlines()
    ]
    if not lines:
        return
    ind = np.unique(np.array([int(j) for _, v in lines for j in v[5:]]) % len(r))
    angles, S = ramps(r[ind], p[ind], **z)
    angles = angles.reshape(3, -1)
    for name, (i, seed, bias, temp, pred, *idx) in lines:
        tag = name + "-" + i
        if tag + "_ramp" in ledger.seen:
            continue
        pairs = []
        for a in map(int, idx):
            m, j = divmod(a, len(r))
            pairs.append((int(r[j, 0]), float(angles[m, np.searchsorted(ind, j)])))
        if tag not in ledger.seen:
            ledger.assess(pairs, tag)
        refined = pol.refine(pairs, int(seed), sweeps=6)
        ledger.assess(refined, tag + "_ramp")
    print(ledger.n, ledger.best)
