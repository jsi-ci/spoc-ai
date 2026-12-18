"""Steepest descent on the two-dimensional manifold of continuous coasts."""

import csv
import time
from argparse import ArgumentParser
from math import sqrt

import numpy as np

from trajectory.bridge import correct, dv, free, make_ta, outbound, res, scales, target
from trajectory.load import udp_module as u
from trajectory.pairs import de, dl
from trajectory.screen import Screen
from trajectory.seeds import A, day, mu


def descend(x, j, k, scr, iterations):
    dest = target(j, k)
    step = 0.15
    for _ in range(iterations):
        _, H = res(x)
        J = H[:, free] * scales
        # The null space is spanned by the last two right singular vectors.
        U = np.linalg.svd(J, full_matrices=True)[2][6:]
        g = np.zeros(8)
        g[2] = u.V / sqrt(2 * (A / x[3] + x[4]))
        g[5] = u.V / sqrt(2 * (mu / x[8] + x[9]))
        grad = U.T @ (U @ (g * scales))
        norm = np.linalg.norm(grad)
        if norm < 0.005:
            break
        direction = -grad * scales / norm
        while step > 0.0015:
            trial = x.copy()
            trial[free] += direction * step
            if (trial[11] - trial[10]) * day > 161:
                step *= 0.4
                continue
            y = correct(trial, dest, steps=8)
            if y is not None:
                row = outbound(y, j, k)
                err = scr.error(row)
                gain = dv(x) - dv(y)
                yield y, row, err, gain
                if err < 2e-8 and gain > 1.0e-5 and (y[11] - y[10]) * day < 162:
                    x = y
                    step = min(0.23, step * 1.35)
                    break
            step *= 0.45
        else:
            break


def tune(paths, prefix, iterations=6, part=0, mod=1):
    t0 = time.time()
    print("start", t0, flush=True)
    make_ta()
    scr = Screen()
    rows = {}
    for f in paths:
        data = np.load(f)
        for z, y in zip(data["x"], data["legs"]):
            j, k = y[:2].astype(int)
            if j not in rows or dv(z) < dv(rows[j][0]):
                rows[j] = (z, k)
    out = []
    src = []
    counter = 0
    with open(prefix + ".csv", "w", newline="") as log:
        wr = csv.writer(log)
        wr.writerow(
            ["trial", "elapsed_s", "E", "L", "dv_mps", "days", "error", "gain_mps", "x"]
        )
        for num, j in enumerate(sorted(rows)[part::mod]):
            x, k = rows[j]
            best = 0.0
            for z, row, err, s in descend(x, j, k, scr, iterations):
                counter += 1
                wr.writerow(
                    [
                        counter,
                        time.time() - t0,
                        j,
                        k,
                        dv(z) + de[j] + dl[k],
                        (z[11] - z[10]) * day,
                        err,
                        s,
                        " ".join("%.17g" % v for v in z),
                    ]
                )
                if err < 2e-8 and (z[11] - z[10]) * day < 162 and dv(x) - dv(z) > best:
                    best = dv(x) - dv(z)
                    src.append(z)
                    out.append(row)
            if num % 10 == 0:
                log.flush()
                np.savez(prefix + ".npz", legs=out, x=src)
                print(num, j, k, counter, len(src), best, time.time() - t0, flush=True)
    np.savez(prefix + ".npz", legs=out, x=src)
    print("end", time.time(), flush=True)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("prefix")
    p.add_argument("paths", nargs="+")
    p.add_argument("--iterations", type=int, default=5)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--mod", type=int, default=1)
    args = p.parse_args()
    tune(args.paths, args.prefix, args.iterations, args.part, args.mod)
