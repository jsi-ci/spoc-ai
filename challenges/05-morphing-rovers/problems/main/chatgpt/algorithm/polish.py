"""Combine independent wider beams per shared morphology."""

import json
import sys
from pathlib import Path

import numpy as np

from beam import plan
from engine import Engine
from model import masks
from multiplex import weights
from record import Log
from verify import check


def polish(name, cache="cache"):
    sim = Engine(cache)
    log = Log(name)
    src = np.load("runs/refine.npz")
    cfg = {}

    def test(rank, width, branch, seed):
        p, gain = src["par"][rank], src["gains"][rank]
        key = str(len(cfg))
        cfg[key] = {
            "mask": p.tolist(),
            "gain": float(gain),
            "beam": width,
            "branches": branch,
            "seed": seed,
            "scale": 16384,
        }
        Path("runs/" + name + ".config").write_text(json.dumps(cfg))
        nxt = plan(
            sim, masks(p)[0], log, width, branch, seed, gain, label=key + ":", bins=30
        )
        prev = routes[rank]
        replace = nxt[:, 0] < prev[:, 0]
        prev[replace] = nxt[replace]
        score = prev[:, 0].mean()
        print(
            "pass",
            key,
            rank,
            gain,
            "new",
            nxt[:, 0].mean(),
            "mixed",
            score,
            "worst",
            prev[:, 0].max(),
            flush=True,
        )
        log.add("beam-mean", "all", key, nxt[:, 0].mean())
        np.save("runs/" + name + "-" + key + ".npy", prev)
        log.add("combined-mean", "all", "runs/" + name + "-" + key + ".npy", score)
        log.flush()

    routes = src["routes"].copy()
    for rank in [0, 1, 2, 3]:
        test(rank, 144, 72, -217323)
    best = np.argmin(routes[:, :, 0].mean(1))
    for width, branch, seed in [(300, 96, -543567), (352, 88, -876205)]:
        test(best, width, branch, seed)
    print("chosen", best, flush=True)
    p = src["par"][best]
    g = src["gains"][best]
    np.savez("runs/" + name + ".npz", par=p, gain=g, routes=routes[best])
    check(weights(masks(p)[0], routes[best, :, 3:], g).tolist(), name + "check")


if __name__ == "__main__":
    polish(*sys.argv[1:])
