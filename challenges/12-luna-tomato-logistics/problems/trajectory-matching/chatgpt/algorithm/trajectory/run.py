"""Reproduce the trajectory search, or continue from the pre-polish checkpoint."""

import argparse
import shutil
import time
from pathlib import Path

import numpy as np

from direct import fast
from direct import solve as direct
from trajectory import bridge, combine, follow, partition, polish, score, search, seeds
from trajectory.rescore import prepare
from trajectory.rescore import run as recheck

ROOT = Path(__file__).resolve().parents[1]
WARM = ROOT / "trajectory/warm"
HISTORY = ROOT / "results/trajectory"


def design_short(pair_list, dest, express=False):
    with dest.with_suffix(".csv").open("w", newline="") as f:
        if express:
            y = fast.generate(pair_list, kg=696.0, trials=1, log=f)
        else:
            y = direct.generate(pair_list, f, 2)
    if len(y) != len(pair_list):
        raise RuntimeError("A direct arc failed. See " + str(dest.with_suffix(".csv")))
    np.savetxt(dest.with_suffix(".txt"), y, fmt="%.17g")


def bank(dst):
    """Cold start. Approximate CPU cost is dominated by reverse propagation."""
    grids = partition.choose(dst)
    design_short(grids["direct"], dst / "short")
    design_short(grids["sprint"], dst / "rush", True)
    early, all_seeds = [], []
    for seed, n in ((2, 220000), (23, 100000), (4, 220000)):
        path = dst / f"seed{seed}.npy"
        a = seeds.seedset(n, seed)
        np.save(path, a)
        all_seeds.append(bridge.read([path]))
        path = dst / f"shortseed{seed}.npy"
        np.save(path, a[a[:, -1] < 150000])
        early.append(bridge.read([path]))
    raw = np.vstack(all_seeds)
    pairs = np.loadtxt(ROOT / "trajectory/pairs.txt", int)

    def stage(name, x, p, tries, policy, count, tolerance=5.0e-8):
        prefix = dst / name
        search.solve(x, p, str(prefix), tries, policy, count, tolerance, 1)
        return np.load(prefix.with_suffix(".npz"))["x"]

    c1 = stage("c1", np.vstack(early), pairs, 12, 19, 1, 1e-7)
    seeds2 = np.vstack([c1, raw])
    p = [stage("p" + str(i), seeds2, pairs[i::4], 16, 4, 2) for i in range(4)]
    seeds3 = np.vstack(p + [c1, raw])
    q = [
        stage("q" + str(i), seeds3, grids["capture"][i::4], 12, 3, 2) for i in range(4)
    ]

    def remaining():
        present = set()
        for f in list(dst.glob("q?.npz")) + list(dst.glob("fill.npz")):
            for row in np.load(f)["legs"]:
                present.add(int(row[0]))
        return np.array(
            [r for r in grids["capture"] if r[0] not in present], int
        ).reshape(-1, 2)

    missing = remaining()
    if len(missing):
        design_short(missing, dst / "mshort")
        stage("fill", np.vstack(q + [seeds3]), missing, 200, 12, 2)
        rare = remaining()
        if len(rare):
            order = {283: 0, 390: 1, 234: 2}
            rare = sorted(rare, key=lambda r: order.get(r[0], 3))
            sources = (
                sorted(dst.glob("q?.npz"))
                + [dst / "fill.npz", dst / "c1.npz"]
                + sorted(dst.glob("p?.npz"))
            )
            follow.follow(rare, sources, str(dst / "add"))


def optimize(dst, cold, iterations):
    dst.mkdir(parents=True, exist_ok=False)
    start = time.time()
    (dst / "start.txt").write_text(str(start))
    if cold:
        bank(dst)
    checkpoint = dst if cold else WARM

    def existing(patterns):
        return [path for pat in patterns for path in sorted(checkpoint.glob(pat))]

    orbit = existing(["q?.npz", "fill.npz"])
    lib = existing(["short.txt", "rush.txt", "mshort.txt"]) + orbit
    if iterations:
        polish.tune(orbit, str(dst / "top"), iterations)
        lib.append(dst / "top.npz")
    lib += existing(["add.npz"])
    legs = combine.load_arcs(lib, False)
    y = combine.solve(legs, True)
    return score.score(y, "optimized", dst, start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "warm", "cold"])
    parser.add_argument("--iterations", type=int, default=11)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--vector", type=Path, default=HISTORY / "006_optimized.json")
    args = parser.parse_args()
    dst = args.directory or ROOT / "runs" / ("trajectory_" + str(time.time_ns()))
    if args.mode == "check":
        dst.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(args.vector, dst / args.vector.name)
        prepare()
        return recheck(dst / args.vector.name)
    return optimize(dst, args.mode == "cold", args.iterations)


if __name__ == "__main__":
    main()
