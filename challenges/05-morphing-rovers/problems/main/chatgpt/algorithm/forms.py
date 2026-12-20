"""Cross-entropy search over terrain masks with a target-seeking policy."""

import sys
import time

import numpy as np

from baseline import base
from engine import Engine
from model import masks
from record import Log


def search(name, cache="cache", generations=24):
    sim = Engine(cache)
    log = Log(name)
    rng = np.random.default_rng(216)
    n = 96
    initial = np.asarray(base).ravel()
    mid = initial.copy()
    scale = np.array(
        [
            [0.15, 0.06, 0.06, 0.15],
            [0.5, 0.25, 0.25, 0.3],
            [1, 0.6, 0.6, 0.55],
            [2, 1.3, 1.3, 1],
        ]
    ).ravel()
    pool = None
    values = None
    for g in range(generations):
        if g == 0:
            pop = mid + scale * rng.normal(size=(n, 16))
            pop[0] = initial
            for j in range(4):
                pop[j + 1] = np.tile(np.array([1.04 + j * 0.14, 0, 0, 0]), 4)
            pop[5] = np.array(
                [[1.25, 0, 0, 0], [1, 0.9, 0, 0], [1, -0.9, 0, 0], [1, 0, 1.2, 0]]
            ).ravel()
        else:
            parents = pool[rng.integers(len(pool), size=n)]
            pop = parents + scale * rng.standard_normal((n, 16)) * (
                10 ** rng.uniform(-1.5, 0.2, (n, 1))
            )
            pop[: n // 4] = rng.multivariate_normal(
                pool.mean(0),
                np.cov(pool.T) * 1.25 + np.diag((scale * 0.06) ** 2),
                n // 4,
            )
        pop[:, ::4] = np.clip(pop[:, ::4], 0.02, 13)
        pop = np.round(pop, 5)
        res = sim.apply(
            np.tile(np.arange(30), n), masks(pop).repeat(30, axis=0), [4, 1.1, 0.0]
        ).reshape(n, 30, 4)
        ts = time.time_ns()
        scores = res[:, :, 0].mean(1)
        for i in range(n):
            log.add("fast-mean", "all", pop[i].tolist(), scores[i], ts)
        if g == 0:
            print("first candidates", scores[:6], "baseline times", res[0, :, 1])
        else:
            scores = np.r_[scores, values]
            pop = np.vstack((pop, pool))
        top = scores.argsort()[:20]
        pool, values = pop[top], scores[top]
        print(g, values[0], values[-1], pool[0].tolist(), flush=True)
        np.save("runs/" + name + ".npy", pool)
        log.flush()


if __name__ == "__main__":
    search(*sys.argv[1:])
