"""Integrity checks for the archived experiment. This does not run the simulator."""

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from decode import encode


def audit():
    files = {p.name for p in Path("archive").iterdir()}
    x = json.loads(Path("best.json").read_text())
    assert len(x) == 19133 and max(map(abs, x)) <= 100 and min(x[60:484:121]) >= 1e-16
    assert (
        hashlib.sha256(Path("official.py").read_bytes()).hexdigest()
        == "f90dbd353ba9b9b9e00afd562a6ee69d809a834e90fbd617ed714aed985ed9d5"
    )
    with open("full_evaluations.csv") as f:
        agg = list(csv.DictReader(f))
    need = {
        i
        for row in agg
        if row["method"] == "beam-mean"
        for i in json.loads(row["parameters"])
    }
    table, transfers, seen = {}, [], set()
    last, ni = 0, 0
    best = float("inf")
    with open("evaluations.csv") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            t = float(row["elapsed_s"])
            assert int(row["evaluation"]) == i and t >= last
            last = t
            m = row["method"]
            assert math.isfinite(float(row["score"]))
            if row["configuration"]:
                assert row["configuration"].split("#")[0] in files
            if i in need:
                table[i] = row
            if m == "ESA.run_single_scenario":
                transfers.append(row)
            if m == "ESA.udp.fitness":
                best = min(best, float(row["score"]))
            if row["scenario"] == "all":
                assert row == agg[ni]
                ni += 1
            if m in ("fast-route", "beam-route"):
                assert 0 <= int(row["scenario"]) < 30
                assert row["parameters"].count(",") in (9, 29)
            key = (m, row["stage"])
            if key not in seen or m in (
                "ESA.run_single_scenario",
                "beam-mean",
                "combined-mean",
            ):
                v = encode(row, table, transfers)
                assert (
                    len(v) == 19133 and np.isfinite(v).all() and np.abs(v).max() <= 100
                )
                if i == 999998:
                    assert v == x
                seen.add(key)
    assert (
        i == 1000002
        and ni == 2445
        and best == 1.364320993423462
        and len(need) == len(table)
    )
    print(
        "Checked",
        i,
        "records,",
        ni,
        "aggregate scores,",
        len(need),
        "route links and the final vector.",
    )


if __name__ == "__main__":
    audit()
