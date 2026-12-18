"""Log arithmetic route-value checks separately from the official UDP runs."""

import csv
import json
import time
from pathlib import Path

import numpy as np

p = Path(__file__).resolve().parents[1]


def audit(path):
    y = np.array(json.loads(path.read_text())[0]["decisionVector"]).reshape(-1, 21)
    a, b, c = np.loadtxt(p / "official/LTL.txt").T
    rates = np.empty((400, 400))
    rates[a.astype(int), b.astype(int)] = c
    mass = (
        np.exp(
            -np.linalg.norm(y[:, 10:19].reshape(-1, 3, 3), axis=2).sum(1)
            * (3.84405e8 / 3.7567696752e5)
            / 311
            / 9.80665
        )
        * 5000
        - 500
    )
    dt = y[:, 19:].sum(1) * 3.7567696752e5 / 86400
    limit = (200 - dt) * rates[tuple(y[:, 1:3].astype(int).T)]
    score = -float(np.minimum(mass, limit).sum())
    stamp = time.time()
    log = path.parent / "arithmetic_checks.csv"
    n = len(log.read_text().splitlines()) if log.exists() else 1
    with log.open("a") as f:
        w = csv.writer(f)
        if n == 1:
            w.writerow(
                [
                    "evaluation",
                    "elapsed_s",
                    "score_without_validation",
                    "representation",
                    "finished_unix",
                ]
            )
        w.writerow(
            [
                n,
                stamp - float((path.parent / "start.txt").read_text()),
                score,
                path.name,
                stamp,
            ]
        )
    print(path, score, np.sum(dt < 15), np.sum(limit < mass))


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:]:
        audit(Path(name))
