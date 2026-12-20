"""Screen every distinct ordered four-station suffix. Run from the project root."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import subprocess
from warm import serialize

HERE = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        edges = work / "input"
        serialize(HERE.parent / "data/spoc/scheduling/candidates.txt", edges)
        for name in ["suffix", "r_suffix"]:
            subprocess.run(
                [
                    "g++",
                    "-O3",
                    "-march=native",
                    "-std=c++17",
                    HERE / (name + ".cpp"),
                    "-o",
                    work / name,
                ],
                check=True,
            )
        pool = (HERE / "start_suffix.txt").read_bytes()
        passes = [
            ("suffix", 132471, 7, 430, 0.102, 560),
            ("r_suffix", 8244, 9, 2650, 0.036, 110),
            ("r_suffix", 49666, 11, 12200, 0.039, 35),
            ("r_suffix", 145880, 15, 42000, 0.055, 35),
        ]
        for exe, seed, iters, steps, temp, n in passes:

            def worker(i):
                argv = [
                    work / exe,
                    edges,
                    *map(str, [seed, iters, steps, temp, 1, i, 2]),
                ]
                return subprocess.check_output(argv, input=pool).splitlines()

            with ThreadPoolExecutor(max_workers=2) as threads:
                rows = sum(list(threads.map(worker, [0, 1])), [])
            rows.sort(key=lambda row: float(row.split()[-1]), reverse=True)
            pool = b"\n".join(rows[:n]) + b"\n"
        Path("suffix_candidates.txt").write_bytes(pool)


if __name__ == "__main__":
    main()
