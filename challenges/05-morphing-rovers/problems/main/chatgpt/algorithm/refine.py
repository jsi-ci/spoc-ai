"""Successive mask selection with increasing trajectory search budgets."""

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


def refine(name, cache="cache", nepoch=5, n=12):
    sim = Engine(cache)
    log = Log(name)
    prior = np.load("runs/screen.npz")["par"]
    rng = np.random.default_rng(945)
    conf = {}
    best = []

    def test(par, gain, width, branches, seed):
        key = str(len(conf))
        conf[key] = {
            "mask": par.tolist(),
            "gain": gain,
            "beam": width,
            "branches": branches,
            "seed": seed,
            "scale": 16384,
        }
        Path("runs/" + name + ".config").write_text(json.dumps(conf))
        routes = plan(
            sim,
            masks(par)[0],
            log,
            width,
            branches,
            seed,
            gain,
            label=key + ":",
            bins=30,
        )
        score = routes[:, 0].mean()
        log.add("beam-mean", "all", key, score)
        log.flush()
        print(
            key,
            round(float(score), 6),
            gain,
            round(float(routes[16, 0]), 4),
            int(routes[5, 1]),
            int(routes[12, 1]),
            flush=True,
        )
        return (score, par, gain, routes, key)

    for i in range(nepoch * n):
        if i < 12:
            par = prior[[1, 0, 2, 3][i % 4]]
            gain = [4, 3, 2.5][i // 4]
        else:
            _, par, gain, _, _ = best[rng.integers(0, min(6, len(best)))]
            par = par.copy()
            scale = rng.uniform(0.10, 0.99)
            par += (
                scale
                * rng.normal(size=16)
                * np.array([0.114, 0.035, 0.035, 0.1] + [0.57, 0.32, 0.32, 0.35] * 3)
            )
            par[::4] = par[::4].clip(0.25, 7)
            if rng.random() < 0.42:
                gain = float(rng.choice([2.5, 3, 3.5, 4, 4.5, 5]))
        best.append(test(par.round(5), gain, 14, 16, -235642))
        best.sort(key=lambda t: t[0])
    top = []
    for _, par, gain, _, _ in best[:9]:
        top.append(test(par, gain, 48, 48, -131716))
    top.sort(key=lambda t: t[0])
    np.savez(
        "runs/" + name + ".npz",
        par=np.array([v[1] for v in top]),
        scores=np.array([v[0] for v in top]),
        routes=np.array([v[3] for v in top]),
        gains=[v[2] for v in top],
    )
    _, par, gain, r, key = top[0]
    print("best key", key, par, flush=True)
    check(weights(masks(par)[0], r[:, 3:], gain).tolist(), name + "check")


if __name__ == "__main__":
    refine(*sys.argv[1:])
