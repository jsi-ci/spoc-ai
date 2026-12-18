"""Generate and score fuel/time trade-offs using ESA's Python evaluator."""

import argparse
import csv
import json
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from archive import select
from bridge import anchor, generate
from esa import combine_scores, udp

lb, ub = map(np.array, udp.get_bounds())
LOG_FIELDS = [
    "elapsed_s",
    "phase",
    "delta_v_m_s",
    "days",
    "eq",
    "ineq_m",
    "score_single",
    "status",
    "seed_parameters",
    "vector",
]


class Record:
    def __init__(self, path, phase, run):
        self.start = int((Path(run) / "start_ns").read_text())
        self.f = open(path, "x", newline="")
        self.phase = phase
        self.writer = csv.writer(self.f)
        self.writer.writerow(LOG_FIELDS)

    def score(self, x, pars=(), verbose=False):
        status = "ok"
        try:
            dv, t, eq, iq = map(float, udp.fitness(list(x), logging=verbose))
            if not (
                np.all(lb <= x) and np.all(x <= ub) and all(z == int(z) for z in x[-7:])
            ):
                status = "bounds"
            elif not (np.isfinite([dv, t, eq, iq]).all() and eq == 0.0 and iq <= 0.0):
                status = "infeasible"
        except Exception as ex:
            dv = t = eq = iq = float("nan")
            status = type(ex).__name__ + " " + str(ex)
        score = combine_scores([[dv, t]]) if status == "ok" else 0.0
        elapsed = (time.time_ns() - self.start) / 1e9
        self.writer.writerow(
            [
                format(elapsed, ".9f"),
                self.phase,
                dv,
                t,
                eq,
                iq,
                score,
                status,
                json.dumps(list(pars), separators=(",", ":")),
                json.dumps(list(x), separators=(",", ":")),
            ]
        )
        return (dv, t) if status == "ok" else (np.inf, np.inf)

    def close(self):
        self.f.close()


def worker(job):
    run, tag, idx, n, seed, width, phases, mode = job
    rng = np.random.default_rng(seed + idx)
    rec = Record(Path(run) / f"{tag}_{idx}.csv", tag, run)
    stats = np.zeros(6, dtype=int)
    rows = []
    for i in range(n):
        total = rng.uniform(0, 2.495)
        burn = np.clip(rng.normal(0.455 + 0.175 * total, 0.13), 0.21, total)
        a = -rng.normal(0.336, 0.045)
        sg = -1
        if rng.random() < 0.12:
            total = burn = 0.0
            a *= rng.choice([-1, 1])
            sg = int(rng.choice([-1, 1]))
        start = 0
        order = [start, 1, -1, -1, -1, -1, -1]
        params = [total - burn, burn, a, rng.normal(0, 0.004), sg]
        cutoff = 1e10
        if mode:
            total = rng.uniform(0, 2.495)
            a = -rng.normal(0.335, 0.027)
            burn = min(total, max(0.10, rng.normal(0.45 + 0.175 * total, 0.13)))
            if total < 0.52:
                burn = max(0.0, total - rng.exponential(0.022))
            if rng.random() < 0.008:
                total = burn = 0.0
            params = [total - burn, burn, a, rng.normal(0, 0.00175), -1]
            # Upper duration target (in days) for opening the last leg
            # from a partial route. A cubic fit is unnecessary here.
            cutoff = (
                1647.0
                - 104.0 * (total - 1)
                + 6 * (total - 1) ** 2
                + max(0.0, 0.48 - total) ** 2 * 100
                + mode
            )
        if mode < 0:
            total = rng.uniform(0.0, 2.495)
            a = -rng.normal(0.330, 0.023)
            burn = min(total, max(0.04, rng.normal(0.46 + 0.162 * total, 0.11)))
            if total < 0.52:
                burn = max(0.0, total - rng.exponential(0.012))
            if rng.random() < 0.014:
                total = burn = 0.0
                a *= rng.choice([-1, 1])
                sg = int(rng.choice([-1, 1]))
            else:
                sg = -1
            params = [total - burn, burn, a, rng.normal(0, 0.00115), sg]
            cutoff = (
                1647.0
                - 104.0 * (total - 1)
                + 6 * (total - 1) ** 2
                + max(0.0, 0.48 - total) ** 2 * 149
                - mode
            )
            if total == 0.0:
                cutoff = 1799.0
        if mode == 100:
            total = rng.uniform(0.025, 2.485)
            a = -rng.normal(0.330, 0.021)
            burn = min(total, max(0.04, rng.normal(0.46 + 0.16 * total, 0.13)))
            if total < 0.52:
                burn = max(0.0, total - rng.exponential(0.013))
            params = anchor([total - burn, burn, a, rng.normal(0, 0.00060), -1])
            if params is None:
                continue
            u = params[0] + params[1]
            cutoff = (
                1647.0
                - 104.0 * (u - 1)
                + 6 * (u - 1) ** 2
                + max(0.0, 0.48 - u) ** 2 * 92
                + 11
            )
        x, s = generate(params, order, width, phases, cutoff)
        stats += s
        if x is None:
            continue
        point = rec.score(x, params, verbose=tag == "pilot" and len(rows) == 0)
        rows.append(point)
        if len(rows) % 50 == 0:
            rec.f.flush()
        if tag == "pilot" and len(rows) < 6:
            print(params, point, x[2:27:4], x[27:], flush=True)
    rec.close()
    keep = select(rows)
    print(
        tag,
        idx,
        "prefix counts",
        stats.tolist(),
        "valid front",
        len(keep),
        "HV",
        combine_scores([rows[i] for i in keep]),
        flush=True,
    )
    return len(rows)


def init(run):
    p = Path(run)
    p.mkdir(exist_ok=True, parents=True)
    if not (p / "start_ns").exists():
        (p / "start_ns").write_text(str(time.time_ns()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="run")
    ap.add_argument("--tag", default="main")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--count", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=25)
    ap.add_argument("--width", type=int, default=6)
    ap.add_argument("--phases", type=int, default=2)
    ap.add_argument("--mode", type=int, default=0)
    a = ap.parse_args()
    init(a.run)
    jobs = [
        (a.run, a.tag, i, a.count, a.seed, a.width, a.phases, a.mode)
        for i in range(a.jobs)
    ]
    t = time.perf_counter()
    if a.jobs == 1:
        worker(jobs[0])
    else:
        with get_context("fork").Pool(a.jobs) as pool:
            print(sum(pool.map(worker, jobs)), "scored")
    print(time.perf_counter() - t, "sec", time.time_ns())


if __name__ == "__main__":
    main()
