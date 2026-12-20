"""ISS optimization driver. Requires NumPy and g++ with C++20 support."""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "official" / "data" / "spoc3" / "cubes" / "data" / "ISS"


def instance():
    lines = []
    for side in ("Initial", "Target"):
        points = np.load(DATA / f"{side}_Config.npy")
        types = np.load(DATA / f"{side}_Cube_Types.npy")
        for pos, color in zip(points, types, strict=True):
            lines.append(" ".join(map(str, (*pos, color))))
    return "\n".join(lines) + "\n"


def load_rows(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def run(engine, prefix, params, sources=(), metadata=None):
    """Call the solver, retaining exact encodings and process start time."""
    raw = instance()
    for item in sources:
        if int(item["matches"]) != 148:
            raise ValueError("Only complete assemblies can be polished")
        raw += item["representation"] + "\n"
    if Path(prefix + ".csv").exists() or Path(prefix + ".json").exists():
        raise FileExistsError(f"Existing output prefix {prefix}. Use a fresh name.")
    args = [prefix, *map(str, params)]
    start = time.time()
    status = {
        "start": start,
        "utc": datetime.fromtimestamp(start, timezone.utc).isoformat(),
        "args": args,
        "source": metadata,
    }
    Path(prefix + ".json").write_text(json.dumps(status, indent=2))
    subprocess.run([str(engine), *args], input=raw, text=True, check=True)
    records = load_rows(prefix + ".csv")
    best = min(records, key=lambda row: float(row["score"]))
    print(f'{prefix} best row {best["evaluation"]}, {best["moves"]} moves, {best["score"]}')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", help="Fresh output prefix (no extension)")
    parser.add_argument("--source", type=Path, help="Refine completed solutions from this ISS CSV")
    parser.add_argument("--rows", nargs="+", type=int, help="Explicit 1-based evaluations in source order")
    parser.add_argument("--seed", type=int, default=149012)
    parser.add_argument("--polish-seed", type=int, default=798251)
    parser.add_argument("--restarts", type=int, default=20)
    parser.add_argument("--width", type=int, default=20)
    parser.add_argument("--branch", type=int, default=6)
    parser.add_argument("--depth", type=int, default=620)
    parser.add_argument("--seconds", type=float, default=1e8, help="Beam time cap")
    parser.add_argument("--classic", action="store_true", help="First beam variant without obstacle terms")
    parser.add_argument("--elite", type=int, default=4, help="How many best solved beams to polish")
    parser.add_argument("--sweeps", type=int, default=60, help="Polishing passes per seed, 0 to omit")
    parser.add_argument("--polish-seconds", type=float, default=1e8)
    parser.add_argument("--no-exchange", action="store_true", help="Disable same-type path exchanges")
    opts = parser.parse_args()
    if min(opts.width, opts.branch, opts.restarts, opts.depth, opts.elite) < 1:
        parser.error("Search widths and counts must be positive")
    if opts.depth > 1000 or opts.sweeps < 0:
        parser.error("Use depth at most 1000 and a nonnegative sweep count")
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        engine = Path(tmp) / "iss"
        subprocess.run(["g++", "-std=c++20", "-O3", "-march=native",
                        str(HERE / "iss.cpp"), "-o", str(engine)],
                       env={**os.environ, "TMPDIR": tmp}, check=True)
        if opts.source:
            source = opts.source
            rows = load_rows(source)
        else:
            source = opts.prefix + "_beam.csv"
            rows = run(engine, opts.prefix + "_beam", [
                opts.seed, opts.width, opts.branch, opts.depth, opts.seconds,
                opts.restarts, int(opts.classic),
            ])
        if opts.sweeps:
            if opts.rows:
                chosen = [rows[i - 1] for i in opts.rows]
            else:
                full = [row for row in rows if int(row["matches"]) == 148]
                chosen = sorted(full, key=lambda row: int(row["moves"]))[:opts.elite]
            if not chosen:
                raise RuntimeError("No complete seed in the beam. Increase --restarts.")
            rows = run(engine, opts.prefix, [
                opts.polish_seed, opts.sweeps, int(not opts.no_exchange), opts.polish_seconds
            ], chosen, {"csv": str(source), "rows": [int(r["evaluation"]) for r in chosen]})
        best = min(rows, key=lambda row: float(row["score"]))
        vector = [v for word in best["representation"].split() for v in divmod(int(word), 6)]
        Path(opts.prefix + "_best.json").write_text(json.dumps(vector + [-1]))


if __name__ == "__main__":
    main()
