"""The only call site for ESA's objective. Append one durable CSV row per call."""

import csv
import fcntl
import json
import time
from pathlib import Path

import numpy as np

import official as esa


def compact(route):
    ids, t, s = route
    return json.dumps(
        [
            np.asarray(ids, int).tolist(),
            np.asarray(t, float).tolist(),
            np.asarray(s, float).tolist(),
        ],
        separators=(",", ":"),
        allow_nan=False,
    )


def parse(rep):
    i, a, s = json.loads(rep)
    return np.asarray(i, int), np.asarray(a, float), np.asarray(s, float)


low, high = np.asarray(esa.udp.get_bounds())


class Log:
    def __init__(self, folder="run"):
        self.folder = Path(folder)
        self.folder.mkdir(exist_ok=True, parents=True)
        self.file = self.folder / "evaluations.csv"
        with (self.folder / "start.json").open("a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            s = f.read()
            if s:
                self.clock = json.loads(s)
            else:
                self.clock = {
                    "utc_ns": time.time_ns(),
                    "monotonic_ns": time.monotonic_ns(),
                }
                json.dump(self.clock, f)

    def score(self, route, stage):
        ids, t, s = route
        assert np.all(np.isfinite(route)) and np.all(ids == np.asarray(ids, int))
        x = esa.convert_to_chromosome(t.tolist() + s.tolist() + ids.tolist())
        assert np.all((x >= low) & (x <= high))
        rep = compact(route)
        with self.file.open("a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0, 2)
            offset = f.tell()
            w = csv.writer(f)
            if not offset:
                w.writerow(
                    [
                        "evaluation",
                        "elapsed_seconds",
                        "score",
                        "stage",
                        "equality",
                        "max_inequality",
                        "visits",
                        "representation_ids_arrivals_stays",
                    ]
                )
                seq = 1
            else:
                f.seek(max(0, offset - 32768))
                seq = int(f.read().rstrip().splitlines()[-1].split(",")[0]) + 1
            fit = esa.udp.fitness(x)
            elapsed = (time.monotonic_ns() - self.clock["monotonic_ns"]) * 1e-9
            val = float(fit[0])
            eq = int(fit[1])
            ineq = float(max(fit[2:]))
            w.writerow([seq, "%.9f" % elapsed, val, stage, eq, ineq, len(ids), rep])
            f.flush()
            assert eq == 0 and ineq <= 0
            return -val, seq

    def records(self):
        with self.file.open() as f:
            for r in csv.DictReader(f):
                yield (
                    -float(r["score"]),
                    int(r["evaluation"]),
                    parse(r["representation_ids_arrivals_stays"]),
                )


def summary(route):
    ids, t, s = route
    k = esa.asteroid_materials[ids[1:]]
    q = np.minimum(s[1:], esa.asteroid_masses[ids[1:]] * 30)
    return np.bincount(k, weights=q, minlength=4).round(2)
