"""One authoritative scorer. A row is appended for every complete fitness call."""

import csv
import json
import time
from pathlib import Path

from official import udp


class Recorder:
    fields = (
        "evaluation",
        "elapsed_seconds",
        "score",
        "origin_violations",
        "path_violations",
        "window_constraint",
        "feasible",
        "tag",
        "paths_json",
    )

    def __init__(self, dirpath, start):
        self.base = Path(dirpath)
        self.base.mkdir(exist_ok=True, parents=True)
        self.start = start
        self.log = self.base / "evaluations.csv"
        self.count = 0
        self.best = float("inf")
        if self.log.exists():
            with self.log.open(newline="") as f:
                for r in csv.DictReader(f):
                    self.count += 1
                    if int(r["feasible"]):
                        self.best = min(self.best, float(r["score"]))

    def evaluate(self, paths, tag="search"):
        assert len(paths) == 12 and all(0 < len(p) <= 500 for p in paths)
        x = udp.convert_to_chromosome(paths)
        assert len(x) == 6000
        score, e1, e2, ineq = map(float, udp.fitness(x))
        self.last = [score, e1, e2, ineq]
        t = time.time() - self.start
        ok = e1 == e2 == 0 and ineq <= 0
        self.count += 1
        with self.log.open("a", newline="") as f:
            w = csv.writer(f)
            if self.count == 1:
                w.writerow(self.fields)
            w.writerow(
                [
                    self.count,
                    f"{t:.6f}",
                    score,
                    int(e1),
                    int(e2),
                    ineq,
                    int(ok),
                    tag,
                    json.dumps(paths, separators=(",", ":")),
                ]
            )
        print(self.count, t, tag, score, e1, e2, ineq, ok, flush=True)
        if ok and score < self.best:
            self.best = score
            entry = {
                "decisionVector": x.tolist(),
                "problem": "wormhole-transportation-network",
                "challenge": "spoc-2-wormhole-transportation-network",
            }
            (self.base / "best.json").write_text(
                json.dumps([entry], separators=(",", ":")) + "\n"
            )
        return score, ok
