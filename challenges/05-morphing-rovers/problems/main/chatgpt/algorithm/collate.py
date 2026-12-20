"""Consolidate all logged evaluations in stable time order. No rescoring."""

import csv
import heapq
import json
import math
from collections import Counter
from contextlib import ExitStack
from pathlib import Path


def stream(f):
    r = csv.DictReader(f)
    for row in r:
        yield float(row["elapsed_s"]), row


def collate(root="runs", out="evaluations.csv"):
    root = Path(root)
    fields = [
        "evaluation",
        "elapsed_s",
        "stage",
        "method",
        "scenario",
        "configuration",
        "parameters",
        "score",
    ]
    counts = Counter()
    winners = {}
    with ExitStack() as stack:
        src = [
            stream(stack.enter_context(f.open())) for f in sorted(root.glob("*.csv"))
        ]
        output = stack.enter_context(open(out, "w", newline=""))
        summary = stack.enter_context(open("full_evaluations.csv", "w", newline=""))
        writer = csv.DictWriter(output, fieldnames=fields)
        other = csv.DictWriter(summary, fieldnames=fields)
        writer.writeheader()
        other.writeheader()
        prev = 0
        for num, (ts, row) in enumerate(heapq.merge(*src, key=lambda item: item[0]), 1):
            score = float(row["score"])
            assert ts >= prev and math.isfinite(score)
            prev = ts
            method = row["method"]
            stage = row["stage"]
            p = row["parameters"]
            row["evaluation"] = num
            row["configuration"] = ""
            if method in ("beam-route", "fast-route"):
                key = ""
                if ":" in p:
                    key, p = p.split(":", 1)
                row["parameters"] = p
                row["configuration"] = stage + ".config" + ("#" + key if key else "")
                code = (stage, key)
                i = int(row["scenario"])
                best = winners.setdefault(code, {})
                if i not in best or best[i][0] > score:
                    best[i] = (score, num)
            elif method == "beam-mean":
                best = winners[stage, p]
                assert (
                    len(best) == 30
                    and abs(sum(a[0] for a in best.values()) / 30 - score) < 1e-5
                )
                row["configuration"] = stage + ".config#" + p
                row["parameters"] = json.dumps(
                    [best[i][1] for i in range(30)], separators=(",", ":")
                )
            elif method == "combined-mean":
                row["configuration"] = stage + ".config#" + Path(p).stem.split("-")[-1]
            elif method == "ESA.run_single_scenario":
                row["configuration"] = "polish.npz"
            writer.writerow(row)
            if row["scenario"] == "all":
                other.writerow(row)
            counts[method] += 1
    print("Evaluations", sum(counts.values()), dict(counts))
    return counts


if __name__ == "__main__":
    collate()
