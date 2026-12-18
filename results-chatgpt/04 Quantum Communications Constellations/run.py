"""Offline-only entry point for the SpOC 2 constellation search and replay."""

from pathlib import Path
import sys, subprocess, os, argparse, datetime, time
from merge import merge


def run():
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["verify", "search"], nargs="?", default="verify")
    parser.add_argument("--out", type=Path, help="Fresh directory for all logs and results")
    parser.add_argument(
        "--file", type=Path, default=base / "best.json", help="Population to verify in verify mode"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Official evaluation workers (search stages use eight)",
    )
    args = parser.parse_args()
    folder = (
        args.out or Path(args.mode + "-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    ).resolve()
    src = args.file.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    os.chdir(base)
    env = dict(
        os.environ,
        RUNDIR=str(folder),
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MPLBACKEND="Agg",
    )

    def execute(*cmd):
        print("Running", *cmd, flush=True)
        subprocess.run(cmd, env=env, check=True)

    if args.mode == "verify":
        (folder / "best.json").write_bytes(src.read_bytes())
        execute(
            sys.executable,
            "validate.py",
            "--workers",
            str(args.workers),
            "--file",
            str(folder / "best.json"),
        )
    else:
        execute(
            "g++",
            "-std=c++17",
            "-O3",
            "-march=native",
            "-ffast-math",
            "-fopenmp-simd",
            "-fPIC",
            "-shared",
            "paths.cpp",
            "-o",
            "paths.so",
        )
        # Fixed stage sizes and RNG seeds reproduce the research configuration.
        for command in [
            "survey.py 3500",
            "check.py",
            "evolve.py 6500",
            "resonate.py 5000",
            "frontier.py fill survey evolve resonance",
            "rings.py 12500",
            "frontier.py fill2 survey evolve resonance rings",
            "polish.py 1100",
            "frontier.py fill3 survey evolve resonance rings polish",
            "densify.py 1300",
            "frontier.py fill4 survey evolve resonance rings polish dense",
            "targeted.py 8200",
            "local.py 1600",
            "quality.py",
        ]:
            execute(sys.executable, *command.split())
        execute(sys.executable, "validate.py", "--workers", str(args.workers))
    merge(folder)
    print("Output directory", folder)


if __name__ == "__main__":
    run()
