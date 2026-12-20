"""Command line entry point. All execution is local."""

import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path


def main():
    os.chdir(Path(__file__).resolve().parent)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "action",
        choices=["verify", "rebuild", "search", "merge"],
        nargs="?",
        default="verify",
    )
    ap.add_argument("--threads", type=int, default=min(7, os.cpu_count() or 1))
    args = ap.parse_args()
    os.environ.update(
        OPENBLAS_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        MPLBACKEND="Agg",
        OMP_NUM_THREADS=str(max(1, args.threads)),
    )
    if args.action == "verify":
        from verify import check

        x = json.loads(Path("best.json").read_text())
        from record import start

        start()
        name = "verification"
        while Path("runs", name + ".csv").exists():
            name += "_again"
        check(x, name)
    elif args.action == "rebuild":
        import numpy as np

        from model import masks
        from multiplex import weights

        src = np.load("archive/transfer.npz")
        x = weights(
            masks(src["par"])[0], src["routes"], float(src["gain"]), src["launch"]
        )
        assert np.array_equal(x, json.loads(Path("best.json").read_text()))
        print("Reconstructed all", len(x), "parameters exactly.")
    elif args.action == "search":
        import shutil
        import tempfile

        folder = Path(tempfile.mkdtemp(prefix="optimization-", dir=Path.cwd()))
        print("New experiment in", folder, flush=True)
        for f in [*Path.cwd().glob("*.py"), Path("sim.cpp")]:
            shutil.copyfile(f, folder / f.name)
        shutil.copytree("data", folder / "data")
        os.chdir(folder)
        from record import start

        start()

        def execute(*argv):
            subprocess.run([sys.executable, *argv], check=True)

        execute("baseline.py")
        execute(
            "-c",
            "from engine import prepare_maps,Path; p=Path('cache'); p.mkdir(exist_ok=True); prepare_maps(p)",
        )
        execute("forms.py", "form")
        execute("routes.py", "route", "form")
        for script in (
            "beam",
            "screen",
            "deep",
            "refine",
            "polish",
            "launch",
            "transfer",
        ):
            execute(script + ".py", script)
        from collate import collate

        collate()
        with open("full_evaluations.csv") as f:
            official = [
                r for r in csv.DictReader(f) if r["method"] == "ESA.udp.fitness"
            ]
        best = min(official, key=lambda r: float(r["score"]))
        Path("new_best.json").write_bytes(Path(best["parameters"]).read_bytes())
        print("Best verified", best["score"], "from", best["stage"])
    else:
        from collate import collate

        collate()


if __name__ == "__main__":
    main()
