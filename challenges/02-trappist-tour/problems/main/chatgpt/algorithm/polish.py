"""Constrained fuel minimization on fixed encounter branches."""

import sys
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from analyze import scan
from bridge import correct, decode
from search import Record


def polish(row, rec):
    f, p, x = row
    x = np.array(x, float)
    p = np.array(p, float)
    info = decode(p, x)
    if info is None or sum(p[:2]) == 0:
        return 0, 0
    # Keep launch epoch close to the same phase of the first planet.
    scale = np.array([0.001, 0.03, 0.025, 0.002])
    width = np.array([0.0032, 0.12, 0.08, 0.008])
    lo = -width
    lo[:2] = np.maximum(lo[:2], -p[:2])
    if p[1] == 0.0 and (p[4] > 0 or p[2] > 0):
        width[1] = 0.0
    bounds = list(zip(lo / scale, width / scale))
    last = {}

    def measure(z):
        key = z.tobytes()
        if key in last:
            return last[key]
        a = p.copy()
        a[:4] += scale * z
        a[:2] = np.maximum(a[:2], 0.0)
        g, v = correct(a, x, info)
        # No admissible vector exists for a failed match or a turn beyond
        # the physical limit. Such iterates supply only constraint residuals.
        if v is not None:
            dv, t = rec.score(v, a)
        else:
            dv, t = np.inf, np.inf
        last[key] = (g, dv, t)
        return last[key]

    # The paid maneuvers are precisely boost + first burn. The remaining
    # encounters are enforced ballistically, so the cost gradient is exact.
    linear = np.r_[scale[:2], 0.0, 0.0] * 100

    def objective(z):
        measure(z)
        return z @ linear

    def radius(z):
        return measure(z)[0]

    minimize(
        objective,
        np.zeros(4),
        method="SLSQP",
        jac=lambda z: linear,
        bounds=bounds,
        constraints=[dict(type="ineq", fun=radius)],
        options=dict(maxiter=32, ftol=1.0e-9, eps=1.0e-5),
    )
    return sum(1 for g, d, t in last.values() if d < np.inf), max(
        0, f[0] - min(d for g, d, t in last.values())
    )


def run_block(job):
    run, tag, i, rows = job
    rec = Record(Path(run) / f"{tag}_{i}.csv", tag, run)
    res = np.array([polish(r, rec) for r in rows])
    rec.close()
    print(
        tag,
        i,
        "feasible",
        int(np.sum(res[:, 0])),
        "mean improvement m/s",
        np.mean(res[:, 1]),
        flush=True,
    )


def main(run="run", tag="polish", limit=0, jobs=6):
    if int(limit) > 0:
        from analyze import contenders

        rows = contenders(run, int(limit))
        n = len(rows)
    else:
        rows, n = scan(run)
    print("front", len(rows), "of", n, flush=True)
    with get_context("fork").Pool(jobs) as pool:
        pool.map(run_block, [(run, tag, i, rows[i::jobs]) for i in range(jobs)])
    print(time.time_ns())


if __name__ == "__main__":
    main(*sys.argv[1:])
