"""Reproduce the phase schedule, or run a shorter two-stage search."""

import argparse
from multiprocessing import get_context
from pathlib import Path

from finish import finish
from polish import main as improve
from search import init, worker

# Per-worker seed trials, first RNG seed, beam width, phase count, policy.
# 0 means basic search, 100 uses the near-maximum first flyby, other
# values select search distributions and duration screens in search.py.
stages = [
    ("pilot", 1, 1000, 25, 6, 2, 0),
    ("wide", 7, 15000, 410, 12, 2, 0),
    ("focused", 7, 65000, 750, 7, 2, 20),
    ("elite", 7, 400000, 5000, 6, 1, 11),
    ("polish", 0),
    ("dense", 8, 720000, 92030, 6, 1, -13),
    ("refine", 18),
    ("anchor", 8, 240000, 160300, 6, 1, 100),
    ("finalpolish", 6),
]


def optimize(path, threads, quick):
    work = path / "workers"
    if path.exists():
        raise FileExistsError("Choose a new results directory.")
    init(work)
    for stage in stages[:2] if quick else stages:
        print("Starting", stage[0], flush=True)
        if len(stage) == 2:
            improve(work, stage[0], stage[1], min(threads, 6))
            continue
        tag, n, count, seed, width, phases, policy = stage
        tasks = [(work, tag, i, count, seed, width, phases, policy) for i in range(n)]
        with get_context("fork").Pool(min(n, threads)) as pool:
            pool.map(worker, tasks)
    finish(work, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument(
        "--threads", type=int, default=8, help="Maximum concurrent worker processes"
    )
    parser.add_argument(
        "--quick", action="store_true", help="Only run the two initial stages"
    )
    args = parser.parse_args()
    optimize(args.out, args.threads, args.quick)
