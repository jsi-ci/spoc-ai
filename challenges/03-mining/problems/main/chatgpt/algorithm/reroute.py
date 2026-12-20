"""Rewire a route by replacing its middle, opening or closing section.

An integer-time beam proposes bridge paths in each direction. The continuous
subproblem accepts only constrained proposals, with every score computed and
logged by the ESA evaluator via Log.score. Start points are evaluation IDs from
the historical CSV, which may be kept separate from the new log folder.
"""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import argparse
import csv
import ctypes as ct
from time import perf_counter

import numpy as np

from edges import build, data
from evaluate import Log, parse, summary
from physics import dv
from polish import _DAYS, _KIND, _solve


class Network:
    def __init__(self, path, reverse):
        self.rev = reverse
        self.arcs = np.memmap(path, dtype="V12", mode="r")
        self.lib = build("_reroute", ["reroute.cpp"])
        P, I = ct.c_void_p, ct.c_int
        self.lib.make_net.argtypes = [P, I, P]
        self.lib.make_net.restype = P
        self.lib.drop_net.argtypes = [P]
        self.lib.drop_net.restype = None
        self.lib.rewire.argtypes = [P, P, I, I, ct.c_double, P, I, I, I, I, P]
        self.lib.rewire.restype = I
        cat = data()
        self.graph = self.lib.make_net(
            self.arcs.ctypes.data, len(self.arcs), cat.ctypes.data
        )

    def close(self):
        if self.graph:
            self.lib.drop_net(self.graph)
            self.graph = None

    def fragments(self, route, val, params, seed, width, depth, limit=500):
        ids, a, s = route
        cost = dv(ids, a[:-1] + s[:-1], a[1:]) * 0.003
        n = len(ids)
        if self.rev:
            ids, a, s, cost = ids[::-1], (1827 - a - s)[::-1], s[::-1], cost[::-1]
        tank = [30.0]
        for i, v in enumerate(cost):
            f = tank[-1]
            if i > 0 and _KIND[ids[i]] == 3:
                f = min(30.0, f + min(s[i], _DAYS[ids[i]]))
            tank.append(f - v)
        old = np.ascontiguousarray(np.array([ids, a, s, tank, np.r_[cost, 0.0]]).T)
        out = np.zeros((limit, 55))
        count = self.lib.rewire(
            self.graph,
            old.ctypes.data,
            n,
            int(self.rev),
            val * 30.0,
            params.ctypes.data,
            seed,
            width,
            depth,
            limit,
            out.ctypes.data,
        )
        for row in out[:count]:
            L, R, m = map(int, row[1:4])
            path = row[4:].reshape(-1, 3)[: m + 1]
            idx = np.r_[ids[:L], path[:, 0].astype(int), ids[R + 1 :]]
            t = np.r_[a[: L + 1], path[1:, 1], a[R + 1 :]]
            finish = 1827.0 if self.rev else t[-1] + _DAYS[idx[-1]]
            if R < n:
                finish = a[R] + s[R]
            duration = np.r_[
                s[:L], path[:-1, 2] - t[L : L + m], finish - path[-1, 1], s[R + 1 :]
            ]
            if self.rev:
                idx, t, duration = (
                    idx[::-1],
                    (1827 - t - duration)[::-1],
                    duration[::-1],
                )
            yield row[0], (idx, t, duration), ("b" if self.rev else "f", L, R)


def seeds(path, nums):
    with open(path) as f:
        for row in csv.DictReader(f):
            v = int(row["evaluation"])
            if v > max(nums):
                return
            if v in nums:
                yield (
                    -float(row["score"]),
                    v,
                    parse(row["representation_ids_arrivals_stays"]),
                )


def search(a):
    t0 = perf_counter()
    log = Log(a.folder)
    nets = [Network(a.net, False), Network(a.back, True)]
    for j, no, base in seeds(a.source, a.ids):
        rng = np.random.default_rng(no + a.seed)
        incumbent = no
        seen = {tuple(base[0])}
        print("begin", no, j, flush=True)
        for step in range(a.rounds):
            u = rng.uniform
            params = np.array(
                [
                    1.0,
                    u(1.05, 1.52),
                    u(0.83, 1.13),
                    u(0.50, 0.66),
                    u(0.47, 0.72),
                    u(0.1, 2.0),
                    u(2.0, 6.0),
                ]
            )
            cand = []
            for net in nets:
                cand.extend(
                    net.fragments(
                        base, j, params, rng.integers(2**30), a.width, a.depth
                    )
                )
            ranked = []
            counts = {}
            for merit, prop, key in sorted(cand, key=lambda q: -q[0]):
                count = counts.get(key, 0)
                counts[key] = count + 1
                ranked.append((merit - 2.5 * count + u(-0.5, 0.5), prop, key))
            trials = scored = 0
            best = (j, incumbent, base)
            for merit, (ids, t, s), key in sorted(ranked, key=lambda q: -q[0]):
                seq = tuple(ids)
                if seq in seen:
                    continue
                seen.add(seq)
                trials += 1
                if trials > a.attempts:
                    break
                ts = _solve(
                    ids,
                    t,
                    s,
                    start=0.0,
                    end=1827.0,
                    weights=None,
                    maxiter=55,
                    reserve=0.02,
                    trace=False,
                )
                if ts is None:
                    continue
                route = ids, *ts
                val, r = log.score(
                    route,
                    "reroute/%d/%d/%d/%d/%s%d-%d" % (no, incumbent, step, trials, *key),
                )
                scored += 1
                if val > best[0] + 1e-8:
                    best = val, r, route
                    print(
                        "gain",
                        round(perf_counter() - t0, 2),
                        no,
                        step,
                        trials,
                        r,
                        val,
                        key,
                        summary(route),
                        flush=True,
                    )
                if scored >= a.budget:
                    break
            j, incumbent, base = best
            print(
                "step",
                round(perf_counter() - t0, 2),
                no,
                step,
                "fragments",
                len(cand),
                "trials",
                trials,
                "scored",
                scored,
                "best",
                incumbent,
                j,
                flush=True,
            )
        print("end", no, incumbent, j, flush=True)
    for net in nets:
        net.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ids", type=int, nargs="+", required=True)
    p.add_argument("--net", default="dense.bin")
    p.add_argument("--back", default="dense_rev.bin")
    p.add_argument("--seed", type=int, default=131)
    p.add_argument("--width", type=int, default=60)
    p.add_argument("--depth", type=int, choices=range(1, 17), default=8)
    p.add_argument("--attempts", type=int, default=120)
    p.add_argument("--budget", type=int, default=48)
    p.add_argument("--rounds", type=int, default=6)
    p.add_argument("--source", default="run/evaluations.csv")
    p.add_argument("--folder", default="run")
    search(p.parse_args())
