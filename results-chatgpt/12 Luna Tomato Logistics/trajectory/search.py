"""Generate libraries of feasible transfers by Newton continuation."""

import argparse
import csv
import time
from math import sqrt
from pathlib import Path

import numpy as np

from trajectory.bridge import (
    correct,
    dv,
    make_ta,
    me,
    ml,
    near,
    outbound,
    pd,
    read,
    target,
)
from trajectory.load import udp_module as u
from trajectory.pairs import base, de, dl
from trajectory.screen import Screen
from trajectory.seeds import A, day, mu


def gain(x, t):
    _, r, _, s = t
    return u.V * (
        np.sqrt(2 * (A / r + x[:, 4]))
        - sqrt(2 * me / r)
        + np.sqrt(2 * (mu / s + x[:, 9]))
        - sqrt(2 * ml / s)
    )


def solve(x, pairs, prefix, ntries, policy, chunk, cut, loop):
    start = time.time()
    print("start", start, len(x), flush=True)
    make_ta()
    screen = Screen()
    filename = Path(prefix)
    filename.parent.mkdir(parents=True, exist_ok=True)
    attempts = open(prefix + ".csv", "w", newline="")
    log = csv.writer(attempts)
    log.writerow(
        [
            "index",
            "elapsed_s",
            "E",
            "L",
            "seed",
            "error",
            "delta_v_mps",
            "duration_days",
            "unix",
        ]
    )
    rows = []
    src = []
    counter = 0
    logn = 0
    rng = np.random.default_rng(108)
    for it in range(loop):
        for p, (j, k) in enumerate(pairs):
            t = target(j, k)
            cost = near(x, t)
            est = gain(x, t)
            blend = policy * (1 if t[1] < 0.04 else 2.6)
            order = cost + (
                np.maximum(est, -125 if t[1] < 0.04 else -217) / blend
                if blend > 0
                else 0
            )
            if it:
                order += rng.uniform(0, 1.3, size=len(x))
            ids = np.argsort(order)
            best = 0
            good = 0
            for idx, n in enumerate(ids[:ntries]):
                if good and est[n] > best - 1:
                    continue
                z = correct(x[n], t)
                counter += 1
                if z is None:
                    continue
                row = outbound(z, j, k)
                err = screen.error(row)
                delta = dv(z)
                dt = (z[11] - z[10]) * day
                logn += 1
                log.writerow(
                    [
                        logn,
                        round(time.time() - start, 6),
                        j,
                        k,
                        n,
                        "%.6g" % err,
                        round(de[j] + dl[k] + delta, 8),
                        round(dt, 8),
                        round(time.time(), 6),
                    ]
                )
                if not err < cut or dt > 165:
                    continue
                if delta < best:
                    best = delta
                    rows.append(row)
                    src.append(z)
                    good += 1
                    if good >= chunk:
                        break
            if (p + 1) % 25 == 0 or p + 1 == len(pairs):
                np.savez(prefix + ".npz", legs=rows, x=src)
                attempts.flush()
                print(
                    p + 1,
                    len(rows),
                    len(set(r[0] for r in rows)),
                    counter,
                    logn,
                    round(time.time() - start, 3),
                    flush=True,
                )
    print("end", time.time())
    attempts.close()


def build(inputs, path):
    direct = np.loadtxt(base / "direct/direct.txt")
    keys = direct[:, :2].astype(int).tolist()
    best = {tuple(r[:2]): r for r in direct}

    def total(r):
        return np.linalg.norm(r[10:19].reshape(3, 3), axis=1).sum() * u.V

    for p in inputs:
        with np.load(p) as data:
            for r in data["legs"]:
                key = tuple(r[:2])
                if key not in best or total(r) < total(best[key]):
                    best[key] = r
    y = np.array([best[tuple(key)] for key in keys])
    print("long legs", sum(y[:, 19:].sum(1) > 10))
    print(
        "DV change m/s",
        np.percentile(
            np.array([total(r) for r in y]) - de - dl[y[:, 1].astype(int)],
            [0, 20, 50, 80, 100],
        ),
    )
    np.savetxt(path, y, fmt="%.17g")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["solve", "build"])
    p.add_argument("output")
    p.add_argument("inputs", nargs="+")
    p.add_argument("--pairs", default=pd / "pairs.txt")
    p.add_argument("--ntries", type=int, default=10)
    p.add_argument("--policy", type=float, default=18.0)
    p.add_argument("--cut", type=float, default=1.0e-7)
    p.add_argument("--chunk", type=int, default=1)
    p.add_argument("--loop", type=int, default=1)
    args = p.parse_args()
    if args.mode == "solve":
        sets = []
        for f in args.inputs:
            if f.endswith(".npz"):
                sets.append(np.load(f)["x"])
            else:
                sets.append(read([f]))
        solve(
            np.vstack(sets),
            np.atleast_2d(np.loadtxt(args.pairs, int)),
            args.output,
            args.ntries,
            args.policy,
            args.chunk,
            args.cut,
            args.loop,
        )
    else:
        build(args.inputs, args.output)
