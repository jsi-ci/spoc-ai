"""Audit CSV structure, IDs and elapsed times without rescoring solutions."""

import csv
import json
import math
import sys
from collections import Counter


def check_log(path):
    previous = -1
    best = float("inf")
    stages = Counter()
    optima = []
    count = 0
    with open(path, newline="") as stream:
        for i, r in enumerate(csv.DictReader(stream), 1):
            count = i
            assert int(r["evaluation"]) == i
            t = float(r["elapsed_seconds"])
            assert math.isfinite(t) and t > previous
            previous = t
            assert float(r["equality"]) == 0 and float(r["max_inequality"]) <= 0
            stages[r["stage"].split("/")[0]] += 1
            key = r["representation_ids_arrivals_stays"]
            ids, a, s = json.loads(key)
            assert len(ids) == len(a) == len(s) == int(r["visits"]) == len(set(ids))
            assert all(isinstance(j, int) and 0 <= j < 10000 for j in ids)
            assert all(0 <= v <= 1827 for v in a)
            assert all(0 <= v <= 60 for v in s)
            assert all(v - u - w >= 0.1 for u, v, w in zip(a, a[1:], s))
            score = float(r["score"])
            assert math.isfinite(score)
            if score < best:
                best = score
                optima = []
            if score == best:
                optima.append((i, key))
    assert count > 0
    report = {
        "evaluations": count,
        "stages": dict(stages),
        "last_elapsed_seconds": previous,
        "best_score": best,
        "best_evaluations": [n for n, _ in optima],
        "same_best_route": len(set(k for _, k in optima)) == 1,
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    check_log(sys.argv[1] if len(sys.argv) > 1 else "evaluations.csv")
