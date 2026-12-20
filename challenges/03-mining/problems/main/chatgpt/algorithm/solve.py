"""Re-run the selected search from the catalogue. No reference route required."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import argparse
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from dp import Graph
from evaluate import Log, compact
from paired import run as paired_search
from polish import polish
from reroute import search
from reverse import reverse


def graph_files(jobs, large=False):
    base = "large" if large else "dense"
    if jobs < 1:
        raise ValueError("jobs must be positive")
    net = base + ".bin"
    back = base + "_rev.bin"
    if not Path(net).is_file():
        extra = (
            [
                "--limits",
                "20",
                "27.5",
                "22",
                "--mass",
                ".29",
                "--minfuel",
                ".16",
                "--price",
                ".00415",
            ]
            if large
            else []
        )
        tmp = net + ".partial"
        subprocess.run(
            [sys.executable, "dense.py", "--jobs", str(jobs), "--output", tmp] + extra,
            check=True,
        )
        Path(tmp).replace(net)
    if (
        not Path(back).is_file()
        or Path(back).stat().st_size != Path(net).stat().st_size
    ):
        reverse(net, back + ".partial")
        Path(back + ".partial").replace(back)
    return net, back


def generate(g, log, seed, choice):
    u = np.random.default_rng(seed).uniform
    price = u(0.56, 0.90)
    p = dict(
        w1=u(1.17, 1.76),
        w2=u(0.82, 1.14),
        price=price,
        cap=u(312, 335),
        beta=u(0.10, 0.51),
        bias=u(-10, 80),
        p2=price * u(0.64, 1.04),
        fuelpen=u(0.12, 0.89),
        flex=int(u(2, 7)),
        delay=int(u(4, 10)),
        nout=choice + 1,
    )
    for i, route in enumerate(g.routes(**p)):
        log.score(route, f"select/{seed}/{i}/grid")
        polished = (route[0], *polish(*route))
        j, r = log.score(polished, f"select/{seed}/{i}/polish")
    print("Start", seed, j, r, flush=True)
    return r


def best(log, lo):
    result = max((r for r in log.records() if r[1] >= lo), key=lambda r: r[0])
    j, n, route = result
    print("Best score", -j, "at", n, flush=True)
    (log.folder / "best.json").write_text(compact(route) + "\n")
    return n


def improve(log, net, back, r, random_seed, rounds, width, depth, attempts, budget):
    search(
        SimpleNamespace(
            net=net,
            back=back,
            ids=[r],
            source=log.file,
            folder=log.folder,
            seed=random_seed - r,
            rounds=rounds,
            width=width,
            depth=depth,
            attempts=attempts,
            budget=budget,
        )
    )
    return best(log, r)


def combine(log, net, back, r, random_seed, rounds, width, depth, attempts, budget):
    paired_search(
        SimpleNamespace(
            net=net,
            back=back,
            ids=[r],
            source=log.file,
            folder=log.folder,
            seed=random_seed - r,
            rounds=rounds,
            width=width,
            depth=depth,
            attempts=attempts,
            budget=budget,
        )
    )
    return best(log, r)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", default="new_run")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument(
        "--quick", action="store_true", help="Stop after the first graph and beam pass."
    )
    a = parser.parse_args()
    log = Log(a.folder)
    net, back = graph_files(a.jobs)
    g = Graph(net)
    r = generate(g, log, 316, 0)
    r = improve(log, net, back, r, 1737, 5, 150, 12, 150, 64)
    if a.quick:
        return
    r = combine(log, net, back, r, 3697, 3, 90, 8, 175, 100)
    net, back = graph_files(a.jobs, large=True)
    r = improve(log, net, back, r, 15791, 3, 180, 12, 180, 95)
    r = combine(log, net, back, r, 9974, 2, 180, 12, 220, 140)


if __name__ == "__main__":
    main()
