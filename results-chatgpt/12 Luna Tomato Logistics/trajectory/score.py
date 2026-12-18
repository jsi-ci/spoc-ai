"""Build valid destination assignments and score complete designs via the original UDP."""

import csv
import json
import sys
import time

import numpy as np
from scipy.optimize import linear_sum_assignment

from trajectory.load import udp_module as u
from trajectory.pairs import base
from trajectory.seeds import day

rates = np.full((400, 400), np.nan)
for (l, d), c in u.udp.ltl_dict.items():
    rates[l, d] = c
assert np.isfinite(rates).all()


def assign(y):
    # Minimize lost mass and use clipped spare capacity to break near ties.
    j, k = y[:, :2].astype(int).T
    assert len(set(j)) == len(set(k)) == len(y)
    mass = (
        np.exp(
            -u.V
            * np.linalg.norm(y[:, 10:19].reshape(-1, 3, 3), axis=2).sum(1)
            / 311
            / u.pk.G0
        )
        * 5000
        - 500
    )
    margin = (200 - y[:, 19:].sum(1)[:, None] * day) * rates[k] - mass[:, None]
    a, b = linear_sum_assignment(
        np.maximum(-margin, 0) - 1e-10 * np.minimum(margin, 1000)
    )
    y[:, 2] = b
    return y


def score(y, name, folder, start):
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "evaluations.csv"
    num = 1 + len(list(folder.glob("[0-9][0-9][0-9]_*.json")))
    x = assign(y).ravel().tolist()
    filename = f"{num:03d}_{name}.json"
    body = [
        dict(
            challenge="spoc-4-luna-tomato-logistics",
            problem="trajectory-matching",
            decisionVector=x,
        )
    ]
    (folder / filename).write_text(
        json.dumps(body, separators=(",", ":"), allow_nan=False)
    )
    from trajectory.rescore import prepare

    prepare()
    run = time.time()
    print("start", run, name, len(x), flush=True)
    result = u.udp.fitness(x)[0]
    end = time.time()
    print("result", result, end - run, end, flush=True)
    header = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if header:
            w.writerow(
                [
                    "evaluation",
                    "elapsed_s",
                    "score",
                    "representation",
                    "started_unix",
                    "finished_unix",
                    "udp_seconds",
                ]
            )
        w.writerow([num, end - start, result, filename, run, end, end - run])
    return result


if __name__ == "__main__":
    folder = base / "results/trajectory"
    start = folder / "start.txt"
    folder.mkdir(exist_ok=True, parents=True)
    if not start.exists():
        start.write_text(str(time.time()))
    name = sys.argv[2]
    score(np.loadtxt(sys.argv[1]), name, folder, float(start.read_text()))
