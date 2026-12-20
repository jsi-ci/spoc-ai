"""Check the ledger, active parameters, saved vector and all proposal references.
This is a consistency audit. Use solve.py replay to recompute ESA fitness.
"""

import csv
from collections import Counter
import json
from pathlib import Path
import math


def audit(root):
    root = Path(root)
    with (root / "evaluations.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    labels = set()
    last = -1
    best = (math.inf, math.inf)
    winner = None
    ok = Counter()
    low = {}
    counts = Counter()
    for n, r in enumerate(rows, 1):
        assert int(r["evaluation"]) == n
        t = float(r["elapsed_seconds"])
        assert t >= last
        last = t
        assert r["label"] not in labels
        labels.add(r["label"])
        k = int(r["spacecraft"])
        pairs = json.loads(r["orbit_phase_pairs_json"])
        assert len(pairs) == k
        counts[k] += 1
        x = [0.0] * 4674
        for j, phase in pairs:
            assert isinstance(j, int) and 0 <= j < 779 and 0 <= phase < math.tau and x[j] < 5
            x[779 + j * 5 + int(x[j])] = float(phase)
            x[j] += 1
        mse = float(r["mse"])
        score = float(r["score"])
        assert int(r["feasible"]) == (mse <= 0.05)
        if mse <= 0.05:
            ok[k] += 1
        expected = k if mse <= 0.05 else 3895 + 1000 * (math.sqrt(mse) - math.sqrt(0.05))
        assert abs(score - expected) < 1e-8
        assert abs(2710 * mse - float(r["squared_error"])) < 1e-7
        low[k] = min(low.get(k, math.inf), mse)
        if (score, mse) < best:
            best = score, mse
            winner = x
            idx = n
    assert winner == json.loads((root / "best_x.json").read_text())
    refs = set()
    for f in (root / "records").glob("*.txt"):
        for line in f.read_text().splitlines():
            label = f.stem + "-" + line.split()[0]
            assert label in labels and label + "_ramp" in labels, label
            refs.add(label)
    print(
        "Logged evaluations",
        len(rows),
        "proposal records",
        len(refs),
        "best row",
        idx,
        "result",
        best,
    )
    print("Fleet sizes", dict(counts), "feasible", dict(ok), "minimum MSE", low)
    print("Unique active parameter lists", len(set(r["orbit_phase_pairs_json"] for r in rows)))
    return rows


if __name__ == "__main__":
    audit(Path(__file__).parent)
