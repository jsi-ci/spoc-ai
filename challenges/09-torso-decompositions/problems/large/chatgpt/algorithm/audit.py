"""Audit evaluation records and reconstruct any logged vector or population."""

from collections import Counter
import csv
import json
import argparse
import importlib
from engine import GRAPHS, HERE, graph, decode


def inspect(name, folder="results", number=None):
    base = HERE / folder / name
    n = len(graph(name))
    ref = json.loads((base / "verification.json").read_text())
    pop = json.loads((base / "solution.json").read_text())[0]["decisionVector"]
    orders = {}
    points = {}
    labels = {}
    selected = {}
    totals = Counter()
    best = 0
    elapsed = -1
    with (base / "evaluations.csv").open() as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            stage = row["stage"]
            totals[stage] += 1
            assert i == int(row["evaluation"]) and float(row["elapsed_s"]) >= elapsed
            elapsed = float(row["elapsed_s"])
            rep = row["permutation_or_refs"]
            if stage in ("population", "verified"):
                refs = list(map(int, rep.split()))
                assert 0 < len(refs) <= 20 and max(refs) < i
                pairs = [points[j] for j in refs]
                w, area = n, 0
                for t0, w0 in sorted(pairs):
                    area += max(w - w0, 0) * (n - t0)
                    w = min(w, w0)
                assert -area == float(row["score"])
                best = min(best, -area)
                if i == number:
                    return [orders[j] + [points[j][0]] for j in refs]
            else:
                t, w = map(int, (row["threshold"], row["width"]))
                assert (
                    0 <= t < n
                    and 0 <= w <= 501
                    and -(n - t) * (n - w) == float(row["score"])
                )
                if rep.startswith("@"):
                    p = orders[int(rep[1:])]
                else:
                    p = decode(rep)
                    assert sorted(p) == list(range(n))
                    totals["stored_orders"] += 1
                points[i] = (t, w)
                orders[i] = p
                labels[i] = row["method"]
                if i == number:
                    return [p + [t]]
    assert number is None, "No such evaluation"
    assert stage == "verified" and ref["score"] == best == float(row["score"])
    assert [orders[j] + [points[j][0]] for j in refs] == pop
    assert [orders[j] + [points[j][0]] for j in ref["rows"]] == pop
    assert [list(reversed(points[j])) for j in refs] == ref["fitness"]
    assert [list(reversed(points[j])) for j in ref["rows"]] == ref["fitness"]
    for j in ref["rows"]:
        selected[labels[j]] = orders[j]
    print(folder, name, i, dict(totals), best, elapsed, flush=True)
    return selected


def regenerate(name):
    selected = inspect(name)
    solver = importlib.import_module(name + "_solver")
    for label, p, _ in solver.candidates():
        if label in selected and list(p) == selected[label]:
            del selected[label]
        if not selected:
            break
    assert not selected, list(selected)
    print(name, "regenerated all selected orders", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", nargs="?", default="all", choices=["all", *GRAPHS])
    parser.add_argument(
        "--row", type=int, help="Print the vector(s) for this evaluation number"
    )
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Also reconstruct orders from the algorithm caches",
    )
    parser.add_argument(
        "--folder", default="results", choices=["results", "recheck", "run"]
    )
    a = parser.parse_args()
    for name in GRAPHS if a.problem == "all" else [a.problem]:
        if a.row:
            print(json.dumps(inspect(name, a.folder, a.row)))
        elif a.regenerate:
            regenerate(name)
        else:
            inspect(name, a.folder)
