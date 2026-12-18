"""One ledger entry per ESA fitness call. All other calculations concern columns
or an auxiliary weighted graph, not objective queries."""

import time, csv, json
from pathlib import Path
import numpy as np
from math import tau, pi


def vector(udp, pairs):
    n = udp.num_orbits
    x = np.zeros(6 * n)
    for j, p in pairs:
        assert 0 <= j < n and 0 <= p < tau and x[j] < 5
        x[n + j * 5 + int(x[j])] = p
        x[j] += 1
    lo, hi = udp.get_bounds()
    assert np.all((x >= lo) & (x <= hi))
    return x


def active(udp, x):
    n = udp.num_orbits
    return [(i, float(x[n + 5 * i + j])) for i in range(n) for j in range(int(x[i]))]


class Ledger:
    def __init__(self, udp, origin, folder="."):
        self.udp = udp
        self.origin = origin
        self.folder = Path(folder)
        self.csv = self.folder / "evaluations.csv"
        self.best = (float("inf"), float("inf"))
        self.n = 0
        self.seen = set()
        if self.csv.exists():
            with self.csv.open() as stream:
                for row in csv.DictReader(stream):
                    self.n += 1
                    self.seen.add(row["label"])
                    self.best = min(self.best, (float(row["score"]), float(row["mse"])))

    def assess(self, pairs, label):
        x = vector(self.udp, pairs)
        (score,), k, mse = self.udp.fitness(x, postprocess=True)
        elapsed = time.time() - self.origin
        assert int(k) == len(pairs)
        self.n += 1
        with self.csv.open("a", newline="") as stream:
            w = csv.writer(stream)
            if self.n == 1:
                w.writerow(
                    [
                        "evaluation",
                        "elapsed_seconds",
                        "score",
                        "spacecraft",
                        "mse",
                        "squared_error",
                        "feasible",
                        "label",
                        "orbit_phase_pairs_json",
                    ]
                )
            w.writerow(
                [
                    self.n,
                    "%.6f" % elapsed,
                    float(score),
                    int(k),
                    float(mse),
                    float(mse * len(self.udp.t)),
                    int(mse <= self.udp.mse_thresh),
                    label,
                    json.dumps(active(self.udp, x), separators=(",", ":")),
                ]
            )
        self.seen.add(label)
        if (score, mse) < self.best:
            self.best = (score, mse)
            (self.folder / "best_x.json").write_text(
                json.dumps(x.tolist(), separators=(",", ":")) + "\n"
            )
            print(
                "record",
                self.n,
                label,
                int(k),
                float(score),
                float(mse),
                float(mse * len(self.udp.t)),
                flush=True,
            )
        return float(score), float(mse)


class Polish:
    """Conditional minimization over a single phase, using the official pulse law."""

    def __init__(self, udp):
        self.u = udp
        self.f = np.r_[udp.db_dro[:, 7], udp.db_lyap[:, 7], udp.db_axial[:, 7]]
        self.steps = udp.dt * 86400 / udp.TU
        self.n = len(udp.t)
        self.p = 1 / (self.steps * self.f)
        self.eps = 1e-6 / self.steps

    def pulse(self, j, x):
        u = self.u
        f = self.f[j]
        a = u._repeating_box_window(u.t, (tau - x) / tau / f, f)
        if j >= u.num_dro:
            a += u._repeating_box_window(u.t, (x + pi) / f, f)
        return a.clip(0, 1)

    def adjust(self, j, x, other, radius=3):
        # On each ramp two samples of a length-ten box share one unit of amplitude.
        # Account for the other train and existing coverage when selecting the split.
        P = self.p[j]
        laws = [(1 - x / tau, -P / tau)]
        if j >= self.u.num_dro:
            laws.append((x + pi, P))
        # Phase interval local to a plateau; include both endpoints and all nearby ramps.
        da = radius / abs(laws[-1][1])
        low = max(0.0, x - da)
        high = min(np.nextafter(tau, 0.0), x + da)
        a = []
        b = []
        u = []
        v = []
        for z, slope in laws:
            centers = (z % 1 + np.arange(-1, int(self.n / P) + 2)) * P
            for center in centers:
                if center < -6 - radius or center > self.n + 6 + radius:
                    continue
                lo, hi = sorted([center + (low - x) * slope, center + (high - x) * slope])
                # Sample t enters or leaves according to clip((t-c +/- 5)/eps).
                for edge in range(int(np.ceil(lo)), int(np.floor(hi + self.eps)) + 1):
                    l = x + (edge - self.eps - center) / slope
                    r = x + (edge - center) / slope
                    a.append(min(l, r))
                    b.append(max(l, r))
                    u.append(edge - 5 if slope > 0 else edge + 5)
                    v.append(edge + 5 if slope > 0 else edge - 5)
        if not a:
            return x
        a = np.array(a)
        b = np.array(b)
        grid = np.unique(np.clip(np.r_[low, high, x, a, b], low, high))
        # Build very small least-squares problems on just the affected samples.
        cells = np.unique(np.r_[u, v])
        cells = cells[(cells >= 0) & (cells < self.n)]
        if not len(cells):
            return x
        free = np.maximum(0, 1 - other[cells])
        target = self.u.target_signal[cells] - np.minimum(1, other[cells])

        def samples(ph):
            res = np.zeros((len(ph), len(cells)))
            for z, slope in laws:
                d = (cells[None, :] - z * P - slope * (ph[:, None] - x) + P / 2) % P - P / 2
                res += ((d + 5) / self.eps).clip(0, 1) - ((d - 5) / self.eps).clip(0, 1)
            return res

        V = samples(grid)
        # For a clipped overlapping pulse, also partition at saturation points.
        den = np.diff(V, axis=0)
        frac = (free - V[:-1]) / np.where(abs(den) > 1e-8, den, 1.0)
        w, t = np.where((frac > 1e-8) & (frac < 1 - 1e-8) & (abs(den) > 1e-8))
        if len(w):
            grid = np.unique(np.r_[grid, grid[w] + frac[w, t] * (grid[w + 1] - grid[w])])
            V = samples(grid)
        R = np.minimum(free, V) - target
        if len(grid) < 2:
            return x
        B = R[:-1]
        D = np.diff(R, axis=0)
        dd = (D**2).sum(1)
        alpha = np.where(dd < 1e-15, 0.5, (-(B * D).sum(1) / np.maximum(dd, 1e-15)).clip(0, 1))
        cost = ((B + alpha[:, None] * D) ** 2).sum(1)
        i = np.argmin(cost + 1e-9 * (dd > 1e-15))
        if cost[i] >= float(np.sum(R[grid.searchsorted(x)] ** 2)) - 1e-8:
            return x
        return float(grid[i] + alpha[i] * (grid[i + 1] - grid[i]))

    def refine(self, pairs, seed=0, sweeps=3, radius=3):
        out = list(pairs)
        M = np.array([self.pulse(*pair) for pair in out])
        total = M.sum(0)
        rng = np.random.default_rng(seed)
        for sweep in range(sweeps):
            changed = False
            for i in rng.permutation(len(out)):
                j, x = out[i]
                z = self.adjust(j, x, total - M[i], radius)
                if z != x:
                    changed = True
                    total -= M[i]
                    M[i] = self.pulse(j, z)
                    total += M[i]
                    out[i] = (j, z)
            if not changed:
                break
        return out


def decode(ledger, files, cols="cols.npz", sweeps=3):
    db = np.load(cols)
    r, p = db["r"], db["p"]
    pol = Polish(ledger.udp)
    for f in files:
        for line in Path(f).read_text().splitlines():
            i, seed, bias, temp, aux, *idx = line.split()
            tag = Path(f).stem + "-" + i
            if tag + "_ramp" in ledger.seen:
                continue
            assert len(idx) > 0
            pairs = [(int(r[int(q), 0]), float(p[int(q)])) for q in idx]
            if tag not in ledger.seen:
                ledger.assess(pairs, tag)
            polished = pol.refine(pairs, int(seed), sweeps)
            ledger.assess(polished, tag + "_ramp")
    print(ledger.n, ledger.best)
