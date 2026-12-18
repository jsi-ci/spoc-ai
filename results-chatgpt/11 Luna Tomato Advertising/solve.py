#!/usr/bin/env python3
"""Offline driver. Never submits, authenticates or contacts an ESA service."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")


def options():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "mode",
        nargs="?",
        default="verify",
        choices=["verify", "replay", "search", "polish", "milp", "refine", "portfolio"],
    )
    p.add_argument(
        "--out", type=Path, help="New run directory. Default is a timestamped local directory."
    )
    p.add_argument("--vector", type=Path, default=ROOT / "best_x.json")
    p.add_argument("--csv", type=Path, default=ROOT / "evaluations.csv")
    p.add_argument("--fleet", type=int, choices=[27, 28, 29], default=28)
    p.add_argument("--seed", type=int, help="Seed override for the selected search.")
    p.add_argument(
        "--rounds", type=int, default=None, help="Number of independent packing proposals."
    )
    p.add_argument("--steps", type=int, help="Search steps per packing proposal.")
    p.add_argument(
        "--reprice",
        action="store_true",
        help="Recompute LP prices instead of using archived prices.",
    )
    p.add_argument(
        "--cold", action="store_true", help="Ignore the partial starting fleet in search mode."
    )
    p.add_argument(
        "--dive",
        action="store_true",
        help="Rebuild a 21-column LP prefix in search mode (SciPy 1.17.0).",
    )
    p.add_argument("--radius", type=int, default=6)
    p.add_argument("--seconds", type=float, default=4.0, help="Time limit on the local phase MILP.")
    a = p.parse_args()
    if a.rounds is not None and a.rounds < 1 or a.steps is not None and a.steps < 1:
        p.error("steps and rounds must be positive")
    if a.cold and a.dive:
        p.error("choose at most one start policy")
    if a.radius < 1 or a.seconds <= 0:
        p.error("radius and time limit must be positive")
    a.vector = a.vector.resolve()
    a.csv = a.csv.resolve()
    return a


def compile_kernels():
    cxx = os.environ.get("CXX", "g++")
    if not shutil.which(cxx):
        raise SystemExit(
            "Install g++ for the native graph search. The milp and polish modes use SciPy directly."
        )
    for stem in ("pack", "softpack"):
        subprocess.run(
            [
                cxx,
                "-Ofast",
                "-march=native",
                "-std=c++17",
                "-shared",
                "-fPIC",
                str(ROOT / (stem + ".cpp")),
                "-o",
                stem + ".so",
            ],
            check=True,
        )


def main():
    start = time.time()
    a = options()
    for line in (ROOT / "ESA_SHA256SUMS").read_text().splitlines():
        sha, name = line.split()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha:
            raise RuntimeError(f"Unexpected ESA input file {name}")
    folder = (a.out or Path(time.strftime("run_%Y%m%d_%H%M%S") + "_" + str(os.getpid()))).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    os.chdir(folder)
    os.environ.setdefault("TMPDIR", str(folder))
    os.environ.setdefault("MPLCONFIGDIR", str(folder / "mpl-cache"))
    print("Run directory", folder, flush=True)
    import numpy as np
    from esa_udp import udp
    from evaluate import active, Ledger, decode, Polish, vector

    log = Ledger(udp, start, folder)
    (folder / "run.json").write_text(
        json.dumps({"origin_unix": start, "arguments": vars(a)}, default=str, indent=2)
    )
    if a.mode in ("verify", "polish"):
        x = np.array(json.loads(a.vector.read_text()), dtype=float)
        if x.shape != (4674,) or not np.isfinite(x).all():
            raise ValueError("Expected 4674 finite numbers")
        bounds = udp.get_bounds()
        if (x < bounds[0]).any() or (x > bounds[1]).any() or (x[:779] % 1).any():
            raise ValueError("Invalid bounds or nonintegral selection")
        pairs = active(udp, x)
        if not np.array_equal(x, vector(udp, pairs)):
            raise ValueError("Use zero for unused phase slots")
        score, mse = log.assess(pairs, "input")
        if a.mode == "polish":
            from joint import joint

            ans = joint(
                Polish(udp), pairs, a.radius, a.seconds, a.seed or 0, sweeps=14, verbose=True
            )
            log.assess(ans, "joint")
    elif a.mode == "replay":
        with a.csv.open(newline="") as stream:
            for n, row in enumerate(csv.DictReader(stream), 1):
                pairs = json.loads(row["orbit_phase_pairs_json"])
                score, mse = log.assess(pairs, row["label"])
                if (
                    int(row["evaluation"]) != n
                    or len(pairs) != int(row["spacecraft"])
                    or abs(score - float(row["score"])) > 1e-6
                    or abs(mse - float(row["mse"])) > 1e-9
                ):
                    raise RuntimeError(f"Discrepancy on evaluation {n}")
        print("Replayed", log.n, "rows")
    else:
        from patterns import parameters, columns
        from pricing import price
        from search import wave
        from soft import decode_soft, refine
        from neighborhoods import lns

        k = a.fleet
        z = parameters(udp)
        np.savez("constants.npz", **z)
        r, ph = columns(**z, threshold=28)
        print("Retained columns", len(r), flush=True)
        if len(r) != 293888 and not (a.reprice and a.cold and a.mode == "search"):
            raise RuntimeError("Column sets differ. Use search --reprice --cold.")
        np.savez_compressed("cols.npz", r=r, p=ph)
        for size in [27, 28, 29] if a.mode == "portfolio" else [k]:
            f = f"lp{size}.npz"
            if a.reprice:
                np.savez_compressed(f, **price(z["y"], r, size))
            else:
                shutil.copyfile(ROOT / "models" / f, f)
        seeds = ROOT / "partial"
        archive = ROOT / "records"

        def base(name):
            return str(archive / name)

        parents28 = [(base("w28_13.txt"), 7), (base("w28_14.txt"), 20), (base("w28_16.txt"), 3)]
        parents27 = [(base("d27_4.txt"), 13), (base("i27_3.txt"), 12), (base("wave27.txt"), 17)]
        parents = {27: parents27, 28: parents28, 29: [(base("wave29.txt"), 9)]}

        def assess(name, soft=False):
            (decode_soft if soft else decode)(log, [name])

        if a.mode != "milp":
            compile_kernels()
        if a.mode == "search":
            seed = a.seed if a.seed is not None else (14 if k == 28 else k)
            init = ()
            if a.dive:
                # The bundled SciPy HiGHS interface is used only for this optional start.
                from partial.fast import dive

                lp = np.load(f"lp{k}.npz")
                dive(z["y"], r, lp["rc"], lp["x"], k, seed, seed + 1, width=1300)
                init = np.loadtxt(f"seed{k}-{seed}.txt", dtype=int)
            elif k == 28 and not a.cold:
                init = np.loadtxt(seeds / "seed28-14.txt", dtype=int)
            wave(
                k,
                10300 if k == 28 else 8200,
                a.steps or 60000,
                a.rounds or 24,
                seed,
                "search.txt",
                init,
            )
            assess("search.txt")
        elif a.mode == "refine":
            refine(
                k,
                parents[k],
                a.seed if a.seed is not None else 2,
                "refine.txt",
                a.rounds or 10,
                a.steps or 40000,
            )
            assess("refine.txt", True)
            pairs = active(udp, json.loads(Path("best_x.json").read_text()))
            log.assess(Polish(udp).refine(pairs, seed=12, sweeps=25, radius=5), "extra-sweeps")
        elif a.mode == "milp":
            lns(k, a.seed or 11, a.rounds or 30, "milp.txt", parents[k])
            assess("milp.txt")
        elif a.mode == "portfolio":
            from experiment import portfolio

            portfolio(log, ROOT, a.rounds)
    print(
        f"{log.n} evaluations, best score {log.best[0]}, MSE {log.best[1]:.15f}, wall time {time.time()-start:.3f} s"
    )


if __name__ == "__main__":
    main()
