"""Generate proposed index sets using the graph kernel. No fitness calls here."""

import ctypes as ct, time, sys
from pathlib import Path
import numpy as np
from ctypes import c_void_p as ptr, c_double, c_int


class Pack:
    def __init__(self, r, y, prices, limit, extra=()):
        self.lib = ct.CDLL(str(Path("pack.so").resolve()))
        self.lib.make.argtypes = [c_int, c_int, ptr, ptr, ptr]
        self.lib.make.restype = ptr
        self.lib.run.argtypes = [ptr, c_int, c_int, c_int, c_double, c_double, ptr, c_int, ptr]
        self.lib.run.restype = c_int
        self.lib.drop.argtypes = [ptr]
        self.lib.drop.restype = None
        priority = prices.copy()
        priority[np.asarray(extra, dtype=int)] = -100
        self.ix = np.argsort(priority)[:limit]
        self.ids = np.full(len(r), -1, np.int32)
        self.ids[self.ix] = np.arange(limit)
        self.r = np.ascontiguousarray(r[self.ix], np.int16)
        self.costs = np.ascontiguousarray(prices[self.ix], float)
        self.ptr = self.lib.make(
            limit, len(y), self.r.ctypes.data, y.ctypes.data, self.costs.ctypes.data
        )

    def __del__(self):
        if getattr(self, "ptr", None):
            self.lib.drop(self.ptr)

    def run(self, seed, k, steps, bias, temp, start=()):
        a = self.ids[np.asarray(start, dtype=int)]
        a = a[a >= 0][:k]
        out = np.zeros(k, np.int32)
        assert (
            k <= 46 and len(a) == len(set(a)) and np.bincount(self.r[a, 0], minlength=1).max() <= 5
        )
        v = self.lib.run(
            self.ptr, seed, k, steps, bias, temp, a.ctypes.data, len(a), out.ctypes.data
        )
        assert len(set(out)) == k and np.bincount(self.r[out, 0]).max() <= 5
        return float(v) / 32, self.ix[out]


def wave(k, size, steps, nrep, seed, out, initial=(), bias=None):
    y = np.load("constants.npz")["y"]
    r = np.load("cols.npz")["r"]
    c = np.load("lp%d.npz" % k)["rc"]
    rng = np.random.default_rng(seed)
    t = time.perf_counter()
    a = Pack(r, y, c, size, initial)
    elite = []
    print("graph", size, "ready in", round(time.perf_counter() - t, 3), "s", flush=True)
    with open(out, "x") as stream:
        for i in range(nrep):
            b = float(rng.uniform(0.09, 0.55)) if bias is None else bias
            temp = float(rng.uniform(1.3, 3.8))
            run_seed = int(rng.integers(1 << 30))
            x = initial
            if elite and rng.random() < 0.78:
                x = elite[int(rng.integers(len(elite)))][1].copy()
                rng.shuffle(x)
                x = x[: int(rng.integers(k // 2, k + 1))]
                temp *= 0.6
            v, ind = a.run(run_seed, k, steps, b, temp, x)
            quality = v + (b - 0.08) * sum(c[ind])
            print(i, run_seed, b, temp, v, *ind, file=stream, flush=True)
            print(i, round(time.perf_counter() - t, 2), round(quality, 2), round(b, 2), flush=True)
            elite.append((quality, ind))
            elite = sorted(elite, key=lambda a: -a[0])[:6]


if __name__ == "__main__":
    wave(
        *map(int, sys.argv[1:6]),
        sys.argv[6],
        np.loadtxt(sys.argv[7], dtype=int).ravel() if len(sys.argv) > 7 else ()
    )
