"""Diversify graph labels, then continuously re-optimize the best terminals."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import argparse
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import numpy as np

from dp import Graph
from evaluate import Log, summary
from polish import polish


def run(a):
    log = Log(a.folder)
    start = perf_counter()
    g = Graph(a.net)

    def one(seed):
        rng = np.random.default_rng(seed)
        u = rng.uniform
        price = u(0.56, 0.90)
        p = dict(
            w1=u(1.17, 1.76),
            w2=u(0.82, 1.14),
            price=price,
            cap=u(312, 335),
            beta=u(0.10, 0.51),
            bias=u(-10, 80),
            p2=price * u(0.64, 1.04),
            fuelpen=u(0.12, 0.89),
            flex=int(u(2, 7)),
            delay=int(u(4, 10)),
            nout=a.nout,
        )
        if a.mode:
            p.update(mode=a.mode)
        sols = []
        for i, route in enumerate(g.routes(**p)):
            ids, arr, stay = route
            j, r = log.score(route, f"sweep/{a.mode}/{seed}/{i}/grid")
            sols.append((j, r, route))
            route2 = (ids, *polish(ids, arr, stay))
            j2, r2 = log.score(route2, f"sweep/{a.mode}/{seed}/{i}/polish")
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
            "".join(map(str, g.x[b[0], -1].astype(int))),
            flush=True,
        )

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, range(a.seed, a.seed + a.runs)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=10)
    p.add_argument("--runs", type=int, default=48)
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--net", default="net.bin")
    p.add_argument("--folder", default="run")
    p.add_argument("--mode", type=int, default=0)
    p.add_argument("--nout", type=int, default=5)
    run(p.parse_args())
