"""Read logged scores, retaining only enough metadata for front selection."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from archive import select
from esa import combine_scores


def scan(run, pattern="*.csv", k=100):
    points = []
    meta = []
    for f in sorted(Path(run).glob(pattern)):
        with open(f) as stream:
            for i, line in enumerate(stream):
                if i == 0:
                    continue
                a = line.split(",", 8)
                if len(a) != 9 or a[7] != "ok":
                    continue
                points.append([float(a[2]), float(a[3])])
                meta.append((f, i))
    indices = select(points, k=k)
    todo = {meta[i]: i for i in indices}
    data = {}
    for f in set(f for f, i in todo):
        with open(f) as stream:
            for i, line in enumerate(stream):
                if (f, i) in todo:
                    a = next(csv.reader([line]))
                    data[todo[f, i]] = (
                        points[todo[f, i]],
                        json.loads(a[8]),
                        json.loads(a[9]),
                    )
    return [data[i] for i in indices], len(points)


def report(rows, n):
    print(
        n, "valid, selected", len(rows), "score", combine_scores([r[0] for r in rows])
    )
    for (dv, t), p, x in rows:
        print(
            "%7.2f %9.4f  %s" % (dv, t, "".join("bcdefgh"[int(i)] for i in x[27:])),
            " ".join("%7.4f" % q for q in p[:4]),
            "legs",
            " ".join("%5.2f" % q for q in x[6:27:4]),
            "rp",
            " ".join("%5.3f" % q for q in x[4:27:4]),
        )


if __name__ == "__main__":
    report(*scan(*sys.argv[1:]))


def contenders(run, limit):
    """Shortlist distinct resonance families close to the attainment curve."""
    groups = {}
    for path in sorted(Path(run).glob("*.csv")):
        with open(path) as file:
            for a in csv.DictReader(file):
                if a["status"] != "ok":
                    continue
                dv, t = float(a["delta_v_m_s"]), float(a["days"])
                d = dv / 1000
                if (
                    dv > 2500
                    or t
                    > 1680
                    - 104 * (d - 1)
                    + 6 * (d - 1) ** 2
                    + 150 * max(0.48 - d, 0) ** 2
                ):
                    continue
                pars = json.loads(a["seed_parameters"])
                x = json.loads(a["vector"])
                if not pars:
                    continue
                # Nearby fuel budgets can reach the same planetary alignment.
                # Preserve diversity by grouping on rounded encounter dates.
                key = tuple(x[27:]) + tuple(round(v) for v in np.cumsum(x[2:27:4]))
                group = groups.setdefault(int(dv / 25), {})
                rank = t + dv * 0.105
                if key not in group or rank < group[key][0]:
                    group[key] = (rank, ([dv, t], pars, x))
    return [
        row
        for group in groups.values()
        for _, row in sorted(group.values(), key=lambda x: x[0])[:limit]
    ]
