"""Optimize routes per pair and destination together over an arc library."""

import time
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from trajectory.load import udp_module as u
from trajectory.pairs import base
from trajectory.score import rates, score
from trajectory.seeds import day


def load_arcs(paths, initial=True):
    arcs = [np.loadtxt(base / "direct/direct.txt")] if initial else []
    for path in paths:
        if str(path).endswith(".txt"):
            arcs.append(np.atleast_2d(np.loadtxt(path)))
        else:
            arcs.append(np.load(path)["legs"])
    legs = np.vstack(arcs)
    return legs[np.argsort(legs[:, 0], kind="stable")]


def values(legs):
    k = legs[:, 1].astype(int)
    dv = u.V * np.linalg.norm(legs[:, 10:19].reshape(-1, 3, 3), axis=2).sum(1)
    mass = np.exp(-dv / 311 / u.pk.G0) * 5000 - 500
    dt = day * legs[:, 19:].sum(1)
    return np.minimum(mass[:, None], (200 - dt[:, None]) * rates[k]), mass, dt


def solve(legs, verbose=False):
    v, m, t = values(legs)
    a, b = legs[:, :2].astype(int).T
    idx = np.unique(a, return_index=True)[1]
    assert len(idx) == 400 and (b == b[idx][a]).all() and len(set(b)) == 400
    best = np.zeros((400, 400), int)
    mat = np.full((400, 400), -np.inf)
    for n, i in enumerate(a):
        use = v[n] > mat[i]
        best[i, use] = n
        mat[i, use] = v[n, use]
    i, d = linear_sum_assignment(mat, maximize=True)
    sel = best[i, d]
    z = legs[sel].copy()
    z[:, 2] = d
    if verbose:
        print("legs and per-route payload statistics")
        for mask in [
            rates.max(0)[d] < 4,
            (rates.max(0)[d] > 4) & (rates.max(0)[d] < 8),
            rates.max(0)[d] > 8,
        ]:
            s = sel[mask]
            print(
                len(s),
                "days",
                np.round(np.percentile(t[s], [0, 20, 50, 80, 100]), 1),
                "kg",
                np.round(np.percentile(mat[i[mask], d[mask]], [0, 20, 50, 80, 100]), 1),
                "capped",
                sum(v[s, d[mask]] < m[s]),
            )
    return z


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--partition", action="store_true")
    parser.add_argument("arcs", nargs="+")
    parser.add_argument("--folder", type=Path, default=base / "results/trajectory")
    args = parser.parse_args()
    folder = args.folder
    folder.mkdir(exist_ok=True, parents=True)
    start = folder / "start.txt"
    if not start.exists():
        start.write_text(str(time.time()))
    y = solve(load_arcs(args.arcs, not args.partition), True)
    score(y, args.name, folder, float(start.read_text()))
