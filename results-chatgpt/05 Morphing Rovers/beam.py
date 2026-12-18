"""Plan trajectories by branching at each distance threshold."""

import ctypes as ct
import json
import sys
import time
from pathlib import Path

import numpy as np

from engine import Engine
from model import chromosome, masks
from record import Log
from verify import check


def plan(
    sim,
    form,
    log,
    beam=48,
    branches=64,
    seed=192,
    gain=4,
    ids=None,
    label="",
    bins=10,
    launches=0,
):
    c = ct.c_int
    p = ct.c_void_p
    fn = sim.dll.plan_batch
    fn.argtypes = [c, p, p, p, p, p, ct.c_float, c, c, c, c, p, p, p]
    fn.restype = None
    ids = np.ascontiguousarray(np.arange(30) if ids is None else ids, "i")
    assert bins in (10, 30) and 0 <= ids.min() and ids.max() < 30
    assert beam > 0 and branches > 0
    n = len(ids)
    forms = np.ascontiguousarray(np.broadcast_to(form, (n, 4, 11, 11)), dtype="f")
    op = np.empty((n, beam * branches * bins, 3 + bins), "f")
    counts = np.zeros(n, "i")
    launches = np.ascontiguousarray(np.broadcast_to(launches, (n,)), dtype="f")
    fn(
        n,
        *(t.ctypes.data for t in (ids, sim.mp, sim.sh, sim.coord, forms)),
        gain,
        bins,
        beam,
        branches,
        seed,
        op.ctypes.data,
        counts.ctypes.data,
        launches.ctypes.data,
    )
    ts = time.time_ns()
    best = []
    for i, scen in enumerate(ids):
        a = op[i, : counts[i]]
        assert len(a) > 0
        for pars, score in zip((a[:, 3:] * 16384).astype("i").tolist(), a[:, 0]):
            log.add("beam-route", scen, label + str(pars).replace(" ", ""), score, ts)
        best.append(a[a[:, 0].argmin()])
    log.flush()
    return np.array(best)


def run(
    name, cache="cache", beam=48, branches=64, seed=192, par=None, gain=4, verify=True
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
    }
    Path("runs/" + name + ".config").write_text(json.dumps(config))
    best = plan(sim, form, log, beam, branches, seed, gain)
    np.save("runs/" + name + ".npy", best)
    print(name, best[:, 0].mean(), (best[:, 1] < 500).sum(), flush=True)
    print(best[:, :3], flush=True)
    if verify:
        check(chromosome(form, gain, best[:, 3:]), name + "check")


if __name__ == "__main__":
    run(*sys.argv[1:])
