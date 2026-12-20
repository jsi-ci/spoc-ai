"""Rescore alternatives with ESA and verify the assembled single chromosome."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from model import masks
from multiplex import weights
from record import Log
from verify import check


def options(par, gain, stages):
    pool = [{} for i in range(30)]
    for stage in stages:
        cfg = json.loads(Path("runs/" + stage + ".config").read_text())
        ok = {
            k: c
            for k, c in cfg.items()
            if c["mask"] == par.tolist() and c["gain"] == gain
        }
        with open("runs/" + stage + ".csv") as stream:
            for row in csv.DictReader(stream):
                if row["method"] != "beam-route":
                    continue
                key, genes = row["parameters"].split(":")
                if key not in ok:
                    continue
                sid = row["scenario"]
                bucket = pool[int(sid)]
                bias = ok[key].get("launch", {}).get(sid, 0)
                score = float(row["score"])
                # Keep the best terminal continuation of each distinct prefix.
                token = (bias, genes.rsplit(",", 1)[1], key, stage)
                if token not in bucket or bucket[token][0] > score:
                    bucket[token] = (score, bias, genes)
    return [sorted(set(b.values())) for b in pool]


def transfer(name="transfer", stages=("refine", "polish", "launch")):
    import torch

    import official

    torch.set_num_threads(1)
    src = np.load("runs/polish.npz")
    par, gain = src["par"], float(src["gain"])
    routes = src["routes"][:, 3:].copy()
    bias = np.zeros(30)
    f = masks(par)[0]
    scores = np.loadtxt("runs/polishcheck.details", skiprows=1, delimiter=",")[
        :, -1
    ].copy()
    pool = options(par, gain, stages)
    log = Log(name)
    udp = official.morphing_rover_UDP()
    for i, alts in enumerate(pool):
        count = 0
        for proxy, delta, genes in alts:
            if proxy >= scores[i] - 0.00001 or count >= 8:
                break
            route = np.array(json.loads(genes)) / 16384
            if np.array_equal(route, routes[i]) and bias[i] == delta:
                continue
            # Complete candidate from the current incumbent and this proposal.
            b, r = bias.copy(), routes.copy()
            b[i], r[i] = delta, route
            x = weights(f, r, gain, b).tolist()
            rover = official.Rover(x)
            result = udp.run_single_scenario(rover, i // 5, i % 5)
            val = float((1 + result[0]) * result[1])
            count += 1
            keep = val < scores[i]
            log.add(
                "ESA.run_single_scenario",
                i,
                {"launch": delta, "offsets": json.loads(genes), "accepted": bool(keep)},
                val,
            )
            log.flush()
            print(i, proxy, val, scores[i], keep, flush=True)
            if keep:
                scores[i], bias, routes = val, b, r
    print("recombined single-route estimate", scores.mean(), flush=True)
    np.savez("runs/" + name + ".npz", par=par, gain=gain, routes=routes, launch=bias)
    check(weights(f, routes, gain, bias).tolist(), name + "check")


if __name__ == "__main__":
    transfer(*sys.argv[1:])
