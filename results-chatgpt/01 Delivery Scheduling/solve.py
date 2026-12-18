"""Offline Python entry point for ESA SpOC Delivery Scheduling."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)  # ESA loads its data relative to the working directory.
os.environ.setdefault("MPLBACKEND", "Agg")
from scoring import Log, chromosome, unpack, pack
from screen import screen
from narrow import focus
from refine import top
from finish import solve


def source_check():
    for path, sha in [
        ("esa.py", "15d206c41941d5310f877b5399d709bdf59d04403698906c6c8d2f1830588c7e"),
        (
            "data/spoc/scheduling/candidates.txt",
            "19efd9d40f28441a79d6a5fb89586f511f3843d4276470ea2549fe2f02d33543",
        ),
    ]:
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha:
            raise ValueError(f"Unexpected file checksum for {path}")


def triples(vector):
    if len(vector) != 1044:
        raise ValueError("Expected a 1,044-entry chromosome")
    ts = [tuple(vector[i : i + 3]) for i in range(24, 1044, 3) if vector[i + 1]]
    if chromosome(unpack(pack(ts)), vector[24::3]) != vector:
        raise ValueError("Expected valid triples and tight activity windows")
    return ts


def recorded_order(row):
    return (
        list(map(int, row["asteroid_order"].split()))
        if row.get("asteroid_order")
        else None
    )


def read_log(path, n):
    with open(path, newline="") as f:
        for record in csv.DictReader(f):
            if int(record["evaluation"]) == n:
                return record
    raise ValueError("No such evaluation")


def compile_kernel():
    subprocess.run(
        [
            "g++",
            "-o",
            "search.so",
            "-O3",
            "-march=native",
            "-ffast-math",
            "-std=c++17",
            "-fPIC",
            "-shared",
            "search.cpp",
        ],
        check=True,
    )


def create_pool(folder, rounds, seed):
    """Start from the data alone and refine an LP-selected initial pool."""
    from windows import worker, adaptive

    compile_kernel()
    worker(1, seed, rounds, folder, 1)
    worker(2, seed + 1, rounds, folder, 2)
    result = folder / "screened.txt"
    screen([folder / "pool1.txt", folder / "pool2.txt"], result)
    adaptive(3, seed + 2, rounds, folder, top([result], 70))
    screen([folder / "adaptive3.txt"], result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        default="verify",
        choices=[
            "verify",
            "decode",
            "optimize",
            "explore",
            "polish",
            "fresh",
            "continue",
            "replay",
        ],
    )
    parser.add_argument(
        "--out", type=Path, help="new output folder relative to this script"
    )
    parser.add_argument("--vector", type=Path, default=Path("best.json"))
    parser.add_argument("--csv", type=Path, default=Path("evaluations.csv"))
    parser.add_argument("--evaluation", type=int, default=1)
    parser.add_argument(
        "--seconds",
        type=float,
        help="seconds per MILP. Default 300 for optimize and 8 otherwise",
    )
    parser.add_argument("--orders", type=int, default=3)
    parser.add_argument("--rounds", type=int, default=12)
    parser.add_argument("--seed", type=int, default=1100)
    parser.add_argument(
        "--flex", type=int, default=250, help="hand-over radius in millidays"
    )
    parser.add_argument(
        "--windows", type=Path, help="use additional space-separated window rows"
    )
    args = parser.parse_args()
    if args.seconds is None:
        args.seconds = 300.0 if args.action == "optimize" else 8.0
    source_check()
    if args.seconds <= 0 or args.rounds < 1 or args.orders < 1 or args.flex < 0:
        parser.error("Invalid time, iteration count, station order count or radius")
    start = time.time()
    folder = args.out or Path("runs") / str(time.time_ns())
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "start.txt").write_text(str(start))
    logger = Log(folder / "history.csv", start)
    if args.action == "verify":
        logger.stage = "verify"
        x = json.loads(args.vector.read_text())
        logger(triples(x), x[24::3])
    elif args.action == "optimize":
        # Reconstruct the allocation from its windows, without reading either
        # of the two saved decision vectors.
        from ordering import order_vector

        # A generated window stream may be passed here too. The selected
        # handover configuration is its final line.
        source = args.windows or Path("champion_windows.txt")
        r = tuple(map(int, source.read_text().splitlines()[-1].split()[:23]))
        logger.stage = "fixed_champion_windows"
        solve(r[:12], r[12:], args.seconds, logger, 0, 10030, target=9.593928)
        if logger.n:
            x = json.loads((folder / "history.json").read_text())
            if sum(v == 7 for v in x[25::3]) <= 25:
                logger.stage = "subset_dp_station7_C"
                logger(triples(x), order_vector(x))
    elif args.action == "polish":
        from ordering import order_vector

        x = json.loads(Path("canonical.json").read_text())
        logger.stage = "subset_dp_station7_C"
        logger(triples(x), order_vector(x))
    elif args.action == "decode":
        record = read_log(args.csv, args.evaluation)
        logger.stage = "decode"
        value = logger(unpack(record["assignment_base64"]), recorded_order(record))
        if value != float(record["score"]):
            raise RuntimeError("Score disagrees with CSV")
    elif args.action == "replay":
        with open(args.csv, newline="") as f:
            logger.stage = "replay"
            for row in csv.DictReader(f):
                if logger(
                    unpack(row["assignment_base64"]), recorded_order(row)
                ) != float(row["score"]):
                    raise RuntimeError(
                        "Score mismatch at evaluation " + row["evaluation"]
                    )
    elif args.action == "continue":
        x = json.loads(args.vector.read_text())
        incumbent = triples(x)
        logger.stage = "restart"
        logger(incumbent, x[24::3])
        order = sorted(range(1, 13), key=lambda j: x[2 * j - 2])
        cuts = [round(1000 * x[2 * j - 1]) for j in order[:-1]]
        logger.stage = "move_boundaries"
        solve(order, cuts, args.seconds, logger, args.flex, args.seed, incumbent)
    else:
        if args.action == "fresh":
            files = [create_pool(folder, args.rounds, args.seed)]
        else:
            files = [Path("windows.txt")]
        if args.windows:
            screen([args.windows], folder / "extra.txt")
            files.append(folder / "extra.txt")
        ranked = top(files, args.orders, 3)
        if args.action == "explore":
            # Revisit the most productive search neighborhood first.
            preferred = tuple(map(int, Path("preferred.txt").read_text().split()))
            ranked = [(preferred, 0.0)] + [(r, v) for r, v in ranked if r != preferred]
        for j, (r, lp) in enumerate(ranked[: args.orders]):
            incumbent = focus(r, logger, args.seconds, args.seed + 100 * j)
            if args.flex:
                logger.stage = f"flex{args.flex}_rank{j}"
                solve(
                    r[:12],
                    r[12:],
                    args.seconds,
                    logger,
                    args.flex,
                    args.seed + 100 * j + 5,
                    incumbent,
                )
    logger.f.close()
    if logger.best == float("inf"):
        raise RuntimeError("No feasible incumbent. Increase the time limit.")
    print("Official score", logger.best, "evaluations", logger.n, "output", folder)
    if args.action in ("verify", "decode"):
        with logger.path.open() as f:
            record = next(csv.DictReader(f))
        print(
            {
                k: v
                for k, v in record.items()
                if k not in ("assignment_base64", "asteroid_order")
            }
        )


if __name__ == "__main__":
    main()
