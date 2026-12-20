"""Generate window proposals by annealing with adaptive A and C prices.

From this directory, run python warm.py --runs 2 3 --output candidates.txt
or choose any of the runs below. Output is one whitespace-separated row
per round: 12 one-based station identifiers, 11 cuts (integer millidays),
and a dual surrogate. It must still be passed through full LP screening,
integer assignment and official evaluation. No integer solutions are
constructed here.

The supplied start files are snapshots of window proposals from preceding
search stages. The fixed random seeds replay the search on our toolchain.
Results may vary across compilers, processors or standard libraries.
"""

from pathlib import Path
import argparse
import json
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
# setup: initial pool, restrict suffix, random seed, dual iterations, steps,
#        reheat temperature, rounds
RUNS = {
    1: (1, False, 26633, 8, 30000, 0.049, 100),
    2: (1, False, 42099, 11, 44000, 0.067, 80),
    3: (2, True, 6221, 9, 18000, 0.032, 150),
    4: (2, True, 83566, 15, 36000, 0.052, 100),
    5: (3, True, 55999, 11, 39000, 0.046, 180),
    6: (4, False, 212222, 13, 97000, 0.055, 90),
}


def serialize(data, path):
    with path.open("w") as f:
        for i, stations in json.loads(data.read_text()).items():
            for j, opportunities in stations.items():
                for tm, a, b, c in opportunities[:7]:
                    print(
                        int(i) - 1,
                        int(j) - 1,
                        round(1000 * tm),
                        f"{a:.6f}",
                        f"{b:.6f}",
                        f"{c:.6f}",
                        file=f,
                    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", nargs="+", type=int, default=[2, 3], choices=RUNS)
    parser.add_argument("--rounds", type=int, help="override the number of rounds")
    parser.add_argument("--output", type=Path, default=Path("warm_windows.txt"))
    parser.add_argument(
        "--data", type=Path, default=HERE.parent / "data/spoc/scheduling/candidates.txt"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, args.output.open("w") as output:
        data = Path(tmp) / "edges"
        serialize(args.data, data)
        for run in args.runs:
            pool, prefix, seed, iters, steps, temp, rounds = RUNS[run]
            exe = Path(tmp) / ("prefix" if prefix else "global")
            if not exe.exists():
                flags = ["-DPREFIX"] if prefix else []
                subprocess.run(
                    [
                        "g++",
                        "-O3",
                        "-march=native",
                        "-std=c++17",
                        *flags,
                        HERE / "warm.cpp",
                        "-o",
                        exe,
                    ],
                    check=True,
                )
            with (HERE / f"start{pool}.txt").open() as seeds:
                params = [seed, iters, steps, temp, args.rounds or rounds]
                subprocess.run(
                    [exe, data, *map(str, params)],
                    stdin=seeds,
                    stdout=output,
                    check=True,
                )


if __name__ == "__main__":
    main()
