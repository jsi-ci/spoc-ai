"""Evolutionary search in independent steering schedules, one per initial bearing."""

import json
import sys
import time
from pathlib import Path

import numpy as np

from engine import Engine
from model import chromosome, masks
from record import Log
from verify import check


def search(name, forms="form", cache="cache", generations=65, n=60, seed=690, index=0):
    sim = Engine(cache)
    log = Log(name)
    rng = np.random.default_rng(seed)
    par = np.load("runs/" + forms + ".npy")[index]
    form = masks(par)[0]
    ids = np.arange(30)
    config = {
        "mask": par.tolist(),
        "gain": 4,
        "threshold": 1.1,
        "scale": 16384,
        "seed": seed,
    }
    Path("runs/" + name + ".config").write_text(json.dumps(config))
    elites = 14
    grid = np.arange(10)
    pool = values = None
    for g in range(generations):
        if g == 0:
            pop = rng.normal(size=(30, n, 10)) * rng.uniform(0.03, 0.28, (30, n, 1))
            pop[:, 0] = 0
            pop[:, 1:10] = np.linspace(-0.24, 0.24, 9)[:, None]
        else:
            parents = pool[ids[:, None], rng.integers(elites, size=(30, n))]
            cut = rng.integers(10, size=(30, n, 1))
            mix = rng.random((30, n, 1)) < 0.32
            pop = np.where(
                mix & (grid < cut),
                pool[ids[:, None], rng.integers(elites, size=(30, n))],
                parents,
            )
            mutate = (grid == cut) | (
                rng.random((30, n, 10)) < rng.uniform(0, 0.35, (30, n, 1))
            )
            pop = pop + mutate * rng.normal(size=(30, n, 10)) * 10 ** rng.uniform(
                -2.8, -0.4, (30, n, 1)
            )
        pop = np.rint(np.clip(pop, -0.5, 0.5) * 16384).astype("i")
        params = np.empty((30 * n, 12), "f")
        params[:, :2] = [4, 1.1]
        params[:, 2:] = pop.reshape(-1, 10) / 16384
        res = sim.apply(ids.repeat(n), form, params).reshape(30, n, 4)
        ts = time.time_ns()
        scores = res[:, :, 0]
        for i in ids:
            for j in range(n):
                log.add("fast-route", i, pop[i, j].tolist(), scores[i, j], ts)
        pop = pop / 16384.0
        if g:
            pop = np.concatenate([pool, pop], 1)
            scores = np.concatenate([values, scores], 1)
        # Limit duplicate fitnesses so the search retains distinct alternatives.
        for i in ids:
            order = np.argsort(scores[i], kind="stable")
            _, inds = np.unique(scores[i, order], return_index=True)
            take = np.r_[order[inds], np.delete(order, inds)][:elites]
            if i == 0:
                pool = np.empty((30, elites, 10))
                values = np.empty((30, elites))
            pool[i] = pop[i, take]
            values[i] = scores[i, take]
        print(g, values[:, 0].mean(), values[:, -1].mean(), flush=True)
        log.flush()
    np.savez("runs/" + name + ".npz", pool=pool, values=values, form=form)
    print(values[:, 0].reshape(6, 5))
    check(chromosome(form, 4, pool[:, 0]), name + "check")


if __name__ == "__main__":
    search(*sys.argv[1:])
