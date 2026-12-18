"""Explore an additional departure turn for isolated initial bearings."""

import json
import sys
from pathlib import Path

import numpy as np

from beam import plan
from engine import Engine
from model import coordinates, masks
from record import Log


def launch(name, cache="cache"):
    sim = Engine(cache)
    log = Log(name)
    src = np.load("runs/polish.npz")
    par, gain = src["par"], float(src["gain"])
    cfg = {}
    d = coordinates()
    a = np.arctan2(d[:, 3] - d[:, 1], d[:, 2] - d[:, 0]) / np.pi
    isolated = np.min(np.abs(a[:, None] - a) + np.eye(30), axis=0) > 0.0225

    def trial(ids, bias, width, branch):
        key = str(len(cfg))
        seed = -956010 - len(cfg) * 800
        cfg[key] = {
            "mask": par.tolist(),
            "gain": gain,
            "beam": width,
            "branches": branch,
            "seed": seed,
            "scale": 16384,
            "launch": dict(zip(map(str, ids), map(float, bias))),
        }
        Path("runs/" + name + ".config").write_text(json.dumps(cfg))
        p = plan(
            sim, masks(par)[0], log, width, branch, seed, gain, ids, key + ":", 30, bias
        )
        print(key, ids.tolist(), bias.tolist(), p[:, 0].round(4), flush=True)
        return p

    idx = np.where(isolated)[0]
    print("isolated", idx, flush=True)
    for k in range(8):
        bias = (
            np.rint(
                (np.clip(gain * a[idx], -1, 1) - (k + 1) / 7 * np.sign(a[idx])) * 32
            )
            / 32
        )
        bias = np.clip(np.round((bias - gain * a[idx]) * 256) / 256, -2, 2)
        trial(idx, bias, 140, 48)
    # Zero-departure adjustment on the remaining routes, for transfer checks.
    trial(np.where(~isolated)[0], np.zeros((~isolated).sum()), 190, 60)


if __name__ == "__main__":
    launch(*sys.argv[1:])
