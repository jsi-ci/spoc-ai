"""Decode a historical CSV evaluation into a decision vector without scoring it."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from model import chromosome, masks
from multiplex import weights


def setting(row):
    filename, _, key = row["configuration"].partition("#")
    config = json.loads((Path("archive") / filename).read_text())
    if key:
        config = config[key]
    if isinstance(config, list):
        config = dict(mask=config, gain=4)
    return config


def route(s):
    return np.array(json.loads(s), float) / 16384


def encode(row, table, transfers):
    method = row["method"]
    params = row["parameters"]
    if method == "ESA.udp.fitness":
        return json.loads(Path(params).read_text())
    if method == "fast-mean":
        return chromosome(masks(json.loads(params))[0])
    if method == "ESA.run_single_scenario":
        previous = np.load("archive/polish.npz")
        r = previous["routes"][:, 3:].copy()
        b = np.zeros(30)
        for t in transfers:
            info = json.loads(t["parameters"])
            if info["accepted"] or t is row:
                i = int(t["scenario"])
                r[i] = np.array(info["offsets"]) / 16384
                b[i] = info["launch"]
        return weights(
            masks(previous["par"])[0], r, float(previous["gain"]), b
        ).tolist()
    config = setting(row)
    f = masks(config["mask"])[0]
    gain = config["gain"]
    if method == "combined-mean":
        r = np.load(params)[:, 3:]
    elif method == "beam-mean":
        r = np.stack([route(table[k]["parameters"]) for k in json.loads(params)])
    else:
        single = route(params)
        r = np.zeros((30, len(single)))
        r[int(row["scenario"])] = single
    if r.shape[1] == 10:
        return chromosome(f, gain, r)
    b = None
    if "launch" in config:
        b = np.zeros(30)
        for idx, v in config["launch"].items():
            b[int(idx)] = v
    return weights(f, r, gain, b).tolist()


def find(index):
    # For route-only trials other offsets can be zero. Read a second time
    # only when a mean points to earlier route records.
    transfers = []
    with open("evaluations.csv") as f:
        for row in csv.DictReader(f):
            if row["method"] == "ESA.run_single_scenario":
                transfers.append(row)
            if int(row["evaluation"]) == index:
                break
        else:
            raise ValueError("No such evaluation")
    table = {}
    if row["method"] == "beam-mean":
        ids = set(json.loads(row["parameters"]))
        with open("evaluations.csv") as f:
            for t in csv.DictReader(f):
                k = int(t["evaluation"])
                if k in ids:
                    table[k] = t
                if len(table) == len(ids):
                    break
    return encode(row, table, transfers), row


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("index", type=int)
    args = ap.parse_args()
    x, row = find(args.index)
    path = Path(f"evaluation-{args.index}.json")
    path.write_text(json.dumps(x, separators=(",", ":")))
    print(path, row["method"], "scope", row["scenario"], "logged score", row["score"])
