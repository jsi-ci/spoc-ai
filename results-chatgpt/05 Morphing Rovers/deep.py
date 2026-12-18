"""Use the time-multiplexed policy to realize more changes in heading."""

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


def deep(
    name, cache="cache", beam=48, branches=48, seed=192, par=None, gain=4, verify=True
):
    sim = Engine(cache)
    if par is None:
        par = np.load("runs/form.npy")[0]
    form = masks(par)[0]
    log = Log(name)
    config = {
        "mask": np.ravel(par).tolist(),
        "gain": gain,
        "threshold": 1.1,
        "scale": 16384,
        "seed": seed,
        "beam": beam,
        "branches": branches,
        "bands": 30,
    }
    Path("runs/" + name + ".config").write_text(json.dumps(config))
    best = plan(sim, form, log, beam, branches, seed, gain, bins=30)
    np.save("runs/" + name + ".npy", best)
    print(name, best[:, 0].mean(), (best[:, 1] < 500).sum(), flush=True)
    print(best[:, :3], flush=True)
    if verify:
        check(weights(form, best[:, 3:], gain).tolist(), name + "check")


if __name__ == "__main__":
    deep(*sys.argv[1:])
