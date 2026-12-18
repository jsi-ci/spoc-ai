"""Rank shared masks using short beam searches over all routes."""

import json
import sys
from pathlib import Path

import numpy as np

from beam import plan
from engine import Engine
from model import masks
from record import Log


def screen(name, cache="cache", repeats=5, n=10):
    sim = Engine(cache)
    log = Log(name)
    rng = np.random.default_rng(42)
    prior = np.load("runs/form.npy")
    config = {}
    best = []
    for epoch in range(repeats):
        for k in range(n):
            key = str(epoch * n + k)
            par = prior[0].copy()
            if epoch == 0:
                par[:4] = [1.16, 0, 0, 0.03]
                if k == 1:
                    par = prior[0]
                if k >= 2:
                    slopes = np.array([[0, 1.1], [0, -1.1], [1.3, 0]])
                    if k % 2:
                        slopes = np.array([[0.25, 1.15], [0.25, -1.15], [-1.45, 0]])
                    if k >= 4:
                        slopes *= 1 + (k // 2 - 2) * 0.35
                    par[4:] = np.column_stack(
                        [np.ones(3) * 1.6, slopes, np.full(3, 0.05)]
                    ).ravel()
            else:
                par = best[rng.integers(min(len(best), 5))][1].copy()
                scale = rng.uniform(0.25, 1.3)
                par += (
                    scale
                    * rng.normal(size=16)
                    * np.array(
                        [0.085, 0.024, 0.024, 0.06] + [0.6, 0.38, 0.38, 0.40] * 3
                    )
                )
                par[::4] = par[::4].clip(0.25, 7)
            par = par.round(5)
            config[key] = par.tolist()
            Path("runs/" + name + ".config").write_text(json.dumps(config))
            routes = plan(
                sim,
                masks(par)[0],
                log,
                beam=12,
                branches=16,
                seed=3042,
                label=key + ":",
            )
            score = routes[:, 0].mean()
            log.add("beam-mean", "all", key, score)
            log.flush()
            best.append((score, par, key, routes))
            best.sort(key=lambda t: t[0])
            print(
                key,
                round(float(score), 5),
                routes[5, 0],
                routes[16, 0],
                best[0][0],
                best[0][2],
                flush=True,
            )
            np.savez(
                "runs/" + name + ".npz",
                par=np.array([v[1] for v in best]),
                scores=np.array([v[0] for v in best]),
                routes=np.array([v[3] for v in best]),
            )


if __name__ == "__main__":
    screen(*sys.argv[1:])
