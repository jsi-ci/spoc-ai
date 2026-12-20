"""Reproduce the three-material search for the selected station windows.

Run from the project root using python dual/three.py --output windows_three.txt
Use --rounds 5 for a short compilation and execution test. The complete run
uses 320 rounds. Its last line supplies the station order and cuts for the
best assignment. The last field is a surrogate and must be omitted when
passing the 23 integers directly to a fixed-window assignment solver.

The starting pool contains ten fractional proposals from prior searches,
ranked by LP objective, keeping distinct five-station prefixes. The C++17
kernel recomputes the dual estimate before the first stochastic restart.
The exact run used g++ -O3 -march=native -std=c++17 with no fast-math.
Other CPUs and compiler versions can change the annealing trajectory.
"""

import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

from warm import serialize

HERE = Path(__file__).resolve().parent
ORIGINAL_DIGEST = "793f91e6f114e1bdc97ba64b47aa5c4ea8f04dce8f58d66646f3de17ead11d61"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("windows_three.txt"))
    parser.add_argument("--rounds", type=int, default=320)
    parser.add_argument("--seed", type=int, default=712397)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("rounds must be positive")
    with tempfile.TemporaryDirectory() as work:
        edges = Path(work) / "edges"
        exe = Path(work) / "three"
        serialize(HERE.parent / "data/spoc/scheduling/candidates.txt", edges)
        subprocess.run(
            [
                "g++",
                "-O3",
                "-march=native",
                "-std=c++17",
                HERE / "three.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        # Random seed, base dual iterations, moves per round, reheat temperature,
        # restart count. The kernel adds a uniform 0 to 3 to the dual iterations.
        cmd = [exe, edges, str(args.seed), "12", "23000", ".029", str(args.rounds)]
        with (HERE / "start_three.txt").open() as initial, args.output.open("w") as dst:
            subprocess.run(cmd, stdin=initial, stdout=dst, check=True)
    raw = args.output.read_bytes()
    if len(raw.splitlines()) != args.rounds:
        raise RuntimeError("Incomplete window stream")
    if args.rounds == 320 and args.seed == 712397:
        match = hashlib.sha256(raw).hexdigest() == ORIGINAL_DIGEST
        print("Byte-for-byte match to the original 320 rows", match)


if __name__ == "__main__":
    main()
