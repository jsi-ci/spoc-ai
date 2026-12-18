"""One path for every call to the original ESA evaluator."""

import base64
import csv
import json
import time
from pathlib import Path
import numpy as np
from esa import udp

FIELDS = [
    "evaluation",
    "elapsed_seconds",
    "score",
    "eq_asteroids",
    "eq_opportunities",
    "ineq_gap",
    "ineq_arrivals",
    "in_bounds",
    "feasible",
    "delivered",
    "stage",
    "assignment_base64",
    "asteroid_order",
]


def pack(triples):
    data = bytearray(340)
    for a, s, k in triples:
        assert 1 <= a <= 340 and 0 <= s <= 12 and 1 <= k <= 7
        assert data[a - 1] == 0
        data[a - 1] = (s << 4) + k if s else 0
    return base64.b64encode(data).decode("ascii")


def unpack(value):
    data = base64.b64decode(value, validate=True)
    assert len(data) == 340
    return [(i, b >> 4, b & 15) for i, b in enumerate(data, 1) if b]


def chromosome(triples, order=None):
    """Use the requested row order and set the windows to their arrival endpoints."""
    windows = [[80.0, 0.0] for _ in range(12)]
    assignments = [[a, 0, 1] for a in range(1, 341)]
    for a, s, k in triples:
        if s == 0:
            continue
        t = udp.flat_db[a, s, k - 1][0]
        lo, hi = windows[s - 1]
        windows[s - 1] = [min(t, lo), max(t, hi)]
        assignments[a - 1] = [a, s, k]
    assert all(lo <= hi for lo, hi in windows)
    if order is not None:
        assert sorted(order) == list(range(1, 341))
        assignments = [assignments[a - 1] for a in order]
    return sum(windows, []) + [v for assignment in assignments for v in assignment]


class Log:
    """One writer per CSV. Elapsed times include search and model construction."""

    def __init__(self, path, start=None):
        self.start = start if start is not None else time.time()
        self.path = Path(path)
        self.n = 0
        self.best = float("inf")
        if self.path.is_file():
            with self.path.open() as f:
                for row in csv.DictReader(f):
                    self.n += 1
                    if int(row["feasible"]):
                        self.best = min(self.best, float(row["score"]))
        self.f = self.path.open("a", newline="", buffering=1)
        self.writer = csv.writer(self.f)
        if not self.n:
            self.writer.writerow(FIELDS)
        self.stage = "milp"
        self.lb, self.ub = map(np.asarray, udp.get_bounds())

    def __call__(self, triples, order=None):
        code = pack(triples)
        x = chromosome(unpack(code), order)
        bounds = bool(len(x) == 1044 and np.all(x >= self.lb) and np.all(x <= self.ub))
        score, e1, e2, gap, arr = udp.fitness(x)
        elapsed = time.time() - self.start
        self.n += 1
        feasible = bool(bounds and e1 == e2 == 0 and gap <= 0 and arr <= 0)
        self.writer.writerow(
            [
                self.n,
                format(elapsed, ".6f"),
                float(score),
                e1,
                e2,
                float(gap),
                arr,
                int(bounds),
                int(feasible),
                sum(x[25 + i] > 0 for i in range(0, 1020, 3)),
                self.stage,
                code,
                " ".join(map(str, order)) if order is not None else "",
            ]
        )
        if feasible and score < self.best:
            self.best = float(score)
            self.path.with_suffix(".json").write_text(json.dumps(x))
            print(
                "record", self.n, round(elapsed, 2), self.stage, self.best, flush=True
            )
        return float(score)
