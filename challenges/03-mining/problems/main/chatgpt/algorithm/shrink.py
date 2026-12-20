"""Limit and sort outbound arcs. The exact continuous solver can adjust flight times."""

import argparse

import numpy as np

from edges import data


def compress(file, output, limits=(16.0, 21.0, 18.0), slack=1.0, stride=1):
    x = data()
    k = x[:, -1].astype(int)
    # Restrict the gap from the cheapest comparable arc per (day, src, dst).
    dt = np.dtype("i2,i2,u2,u2,f4")
    h = np.memmap(file, dtype=dt, mode="r")
    hold = []
    total = 0
    for start in range(0, len(h), 3000000):
        e = h[start : start + 3000000]
        i, j, t, w, v = [e[f"f{z}"] for z in range(5)]
        cost = w + v * 0.003
        bound = np.where(
            (k[i] == 1) | (k[j] == 1),
            limits[1],
            np.where((k[i] == 3) | (k[j] == 3), limits[2], limits[0]),
        )
        mask = (cost <= bound) & (t % stride == 0)
        e = e[mask]
        i, j, t, w, v = [e[f"f{z}"] for z in range(5)]
        key = (t.astype("i8") * 10000 + i) * 10000 + j
        order = np.argsort(key, kind="stable")
        key = key[order]
        cost = cost[mask][order]
        start_idx = np.r_[0, np.flatnonzero(key[1:] != key[:-1]) + 1]
        if len(key) == 0:
            continue
        best = np.repeat(
            np.minimum.reduceat(cost, start_idx), np.diff(np.r_[start_idx, len(cost)])
        )
        good = order[cost <= best + slack]
        hold.append(e[good])
        total += len(good)
    print(total, "arcs retained")
    e = np.concatenate(hold)
    key = e["f2"].astype("i4") * 10000 + e["f0"]
    e[np.argsort(key, kind="stable")].tofile(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limits", type=float, nargs=3, default=[16.0, 21.0, 18.0])
    p.add_argument("--slack", type=float, default=1.0)
    p.add_argument("--stride", type=int, default=1)
    p.add_argument("--file", default="edges.bin")
    p.add_argument("--output", default="net.bin")
    a = p.parse_args()
    compress(**vars(a))
