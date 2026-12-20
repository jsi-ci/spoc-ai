"""Small continuation steps to transfer successful trajectories across inclinations."""

import csv
import sys
import time

import numpy as np

from trajectory.bridge import const, correct, dv, make_ta, near, outbound, target
from trajectory.pairs import de, dl
from trajectory.screen import Screen
from trajectory.search import gain
from trajectory.seeds import day


def follow(targets, sources, prefix):
    start = time.time()
    print("start", start, flush=True)
    make_ta()
    screen = Screen()
    xs = np.vstack([np.load(f)["x"] for f in sources])
    out = []
    src = []
    fil = open(prefix + ".csv", "w")
    logfile = csv.writer(fil)
    logfile.writerow(
        [
            "index",
            "elapsed_s",
            "E",
            "L",
            "from_index",
            "stage",
            "dv_mps",
            "days",
            "error",
            "x",
        ]
    )
    count = 0
    for j, k in targets:
        t = target(j, k)
        order = near(xs, t)
        if j == 283:
            order += (xs[:, 2] / 0.003) ** 2
        if k in [0, 116]:
            order += (xs[:, 7] / 0.035) ** 2
        val = gain(xs, t)
        nsuccess = 0
        best = 0
        for n in np.argsort(order + val / 14)[:32]:
            z = xs[n]
            origin = z[const].copy()
            for step in (1, 5, 14):
                x = z.copy()
                for s in range(step):
                    newdest = (
                        t if s + 1 == step else origin + (t - origin) * (s + 1) / step
                    )
                    x = correct(x, newdest, steps=14)
                    if x is None:
                        break
                if x is not None:
                    r = outbound(x, j, k)
                    err = screen.error(r)
                    count += 1
                    logfile.writerow(
                        [
                            count,
                            time.time() - start,
                            j,
                            k,
                            n,
                            step,
                            dv(x) + de[j] + dl[k],
                            (x[11] - x[10]) * day,
                            err,
                            " ".join("%.17g" % v for v in x),
                        ]
                    )
                    fil.flush()
                    if err < 3.0e-8 and (x[11] - x[10]) * day < 162:
                        print(
                            "ready",
                            j,
                            k,
                            n,
                            step,
                            dv(x),
                            err,
                            time.time() - start,
                            flush=True,
                        )
                        nsuccess += 1
                        if dv(x) < best:
                            out.append(r)
                            src.append(x)
                            best = dv(x)
                            np.savez(prefix + ".npz", legs=out, x=src)
                    break
            if nsuccess >= 3:
                break
        print("end pair", j, k, time.time() - start, flush=True)
    fil.close()
    print("end", time.time(), flush=True)


if __name__ == "__main__":
    follow(np.loadtxt(sys.argv[1], dtype=int, ndmin=2), sys.argv[3:], sys.argv[2])
