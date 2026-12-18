"""Generate compatible prefix/suffix pairs and refine their meeting times."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import argparse
import ctypes as ct
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import numpy as np

from edges import build, data
from evaluate import Log, summary
from polish import polish


class Join:
    def __init__(self, path="dense.bin", back="dense_rev.bin"):
        self.edges = np.memmap(path, mode="r", dtype="V12")
        self.back = np.memmap(back, mode="r", dtype="V12")
        assert len(self.edges) == len(self.back)
        self.x = data()
        self.f = build("_join", ["join.cpp"]).join_search
        self.f.argtypes = [ct.c_void_p] * 3 + [
            ct.c_longlong,
            ct.c_void_p,
            ct.c_int,
            ct.c_void_p,
        ]
        self.f.restype = ct.c_int

    def routes(self, p, nout):
        out = np.full((nout, 3, 128), -1.0)
        n = self.f(
            self.x.ctypes.data,
            self.edges.ctypes.data,
            self.back.ctypes.data,
            len(self.edges),
            p.ctypes.data,
            nout,
            out.ctypes.data,
        )
        for x in out[:n]:
            ids, arr, stay = x[:, x[0] >= 0].copy()
            yield ids.astype(int), arr, stay


def run(a):
    log = Log(a.folder)
    start = perf_counter()
    g = Join(a.net, a.back)

    def one(seed):
        rng = np.random.default_rng(seed)
        u = rng.uniform
        price = u(0.61, 0.86)
        side = seed % 2
        t = int(u(435, 810))
        cut = t if side == 0 else 1827 - t
        p = np.array(
            [
                u(1.16, 1.56),
                u(0.91, 1.09),
                price,
                u(318, 328),
                u(0.06, 0.32),
                u(-5, 70),
                int(u(2, 6)),
                cut,
                side,
                price * u(0.64, 0.99),
                u(0.12, 0.75),
                u(0.25, 1.3),
                a.tol,
                u(0, 0.35),
            ],
            float,
        )
        sols = []
        for i, route in enumerate(g.routes(p, a.nout)):
            ids, arr, stay = route
            label = f"join/{seed}/{i}"
            if a.tol == 0:
                j, r = log.score(route, label + "/grid")
                sols.append((j, r, route))
            route2 = (ids, *polish(ids, arr, stay))
            j2, r2 = log.score(route2, label + "/polish")
            sols.append((j2, r2, route2))
        if not sols:
            print("empty", seed)
            return
        best, num, b = max(sols, key=lambda t: t[0])
        print(
            "%.1f" % (perf_counter() - start),
            seed,
            num,
            round(best, 6),
            summary(b),
            cut,
            "".join(map(str, g.x[b[0], -1].astype(int))),
            flush=True,
        )

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, range(a.seed, a.seed + a.runs)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=10)
    p.add_argument("--runs", type=int, default=32)
    p.add_argument("--jobs", type=int, default=5)
    p.add_argument("--net", default="dense.bin")
    p.add_argument("--back", default="dense_rev.bin")
    p.add_argument("--folder", default="run")
    p.add_argument("--tol", type=float, default=0)
    p.add_argument("--nout", type=int, default=10)
    run(p.parse_args())
