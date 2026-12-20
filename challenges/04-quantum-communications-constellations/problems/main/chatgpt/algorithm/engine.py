"""Common evaluator, fast screening and durable per-worker logs."""

import ctypes as ct
import csv, time, os, sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from udp import udp, combine_scores
import subset

root = Path(os.environ.get("RUNDIR", "run"))
columns = "a1 e1 i1 w1 eta1 a2 e2 i2 w2 eta2 S1 P1 F1 S2 P2 F2 r1 r2 r3 r4".split()
header = [
    "finish_ns",
    "stage",
    "worker",
    "local_id",
    "evaluator",
    "j1",
    "j2",
    "c_rover",
    "c_sat",
    "single_score",
] + columns


def start():
    root.mkdir(exist_ok=True, parents=True)
    file = root / "start_ns"
    if not file.exists():
        with open(file, "x") as out:
            print(time.time_ns(), file=out)
    return int(file.read_text())


def positions():
    rr = np.concatenate(
        [
            udp.construct_rover_pos(udp.lambdas[i : i + 4], udp.phis[i : i + 4])
            for i in range(0, 100, 4)
        ]
    )
    a, b = udp.lambdas, udp.phis
    p = np.c_[np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)]
    return np.ascontiguousarray(rr[:, 1:].transpose(1, 0, 2)), np.arccos(
        np.clip(p @ p.T, -1, 1)
    ) * udp.R_p


rovers, sep = positions()
allids = np.arange(100, dtype=np.int32)


@lru_cache(maxsize=256)
def propagate(a, e, i, w, S, P, F):
    sats = udp.generate_walker(int(S), int(P), int(F), a, e, i, w, udp._t0)
    err, pos, _ = sats.sgp4(udp.jds[1:], udp.frs[1:])
    if err.any():
        raise ValueError("Propagation failed")
    return pos


def positions_for(x):
    first = propagate(*x[:4], *x[10:13])
    second = propagate(*x[5:9], *x[13:16])
    pos = np.ascontiguousarray(np.concatenate((first, second, udp.pos_m[:, 1:])).transpose(1, 0, 2))
    return len(first), len(second), pos


@lru_cache(None)
def kernel():
    fun = ct.CDLL("./paths.so").evaluate
    da = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    ia = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
    fun.argtypes = [ct.c_int, ct.c_int, da, da, da, ct.c_double, ct.c_double, da, ia, ct.c_int]
    fun.restype = ct.c_double
    return fun


class Log:
    def __init__(self, stage, worker):
        self.stage = stage
        self.worker = worker
        self.count = 0
        self.f = open(root / f"{stage}-{worker}.csv", "x", buffering=65536)
        self.writer = csv.writer(self.f, lineterminator="\n")
        self.writer.writerow(header)

    def write(self, x, values, method):
        a, b, c, d = map(float, values)
        self.count += 1
        score = -10000 * max(0, 1.2 - a) * max(0, 1.4 - b) if max(c, d) <= 0 else 0
        self.writer.writerow(
            [time.time_ns(), self.stage, self.worker, self.count, method, a, b, c, d, score, *x]
        )
        if self.count % 250 == 0 or method == "ESA":
            self.f.flush()
        return a if max(c, d) <= 0 else a + 1 + max(c, d) / 1000

    def fast(self, x, ids=allids, pos=None):
        out = np.empty(8)
        kernel()(
            *(positions_for(x) if pos is None else pos), rovers, sep, x[4], x[9], out, ids, len(ids)
        )
        y = list(x[:16]) + out[4:].astype(int).tolist()
        return self.write(y, out[:4], "screen"), y

    def exact(self, x):
        lo, hi = udp.get_bounds()
        assert (
            np.all(np.isfinite(x)) and np.all(np.asarray(x) >= lo) and np.all(np.asarray(x) <= hi)
        )
        assert all(v == int(v) for v in x[10:])
        f = udp.fitness(list(x))
        self.write(x, f, "ESA")
        return f

    def close(self):
        self.f.close()


def rows(pattern="*", method=None):
    for p in sorted(root.glob(pattern + "-*.csv")):
        with open(p) as fh:
            data = csv.reader(fh)
            next(data, None)
            for s in data:
                if len(s) == len(header) and (method is None or s[4] == method):
                    yield s


def parse(s):
    return [*map(float, s[10:20]), *map(int, s[20:])]


def report(pattern="*", method=None):
    data = [
        s for s in rows(pattern, method) if max(float(s[7]), float(s[8])) <= 0 and float(s[5]) < 1.2
    ]
    p = np.array([list(map(float, s[5:7])) for s in data]).reshape(-1, 2)
    if not len(p):
        return
    ix = subset.select(p)
    print(len(data), len(ix), subset.score(p[ix]), "min", p[:, 0].min())
    for i in ix[:: max(1, len(ix) // 18)]:
        print("%.6f %.6f" % (tuple(p[i])), np.round(parse(data[i])[:10], 4), data[i][20:])


if __name__ == "__main__":
    report(*sys.argv[1:])
