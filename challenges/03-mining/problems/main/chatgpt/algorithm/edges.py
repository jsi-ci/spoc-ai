"""Generate a sparse time-dependent adjacency list in parallel."""

import argparse
import ctypes as ct
import os
import pathlib
import subprocess

import numpy as np


def build(lib, sources):
    target = pathlib.Path(lib + ".so")
    if not target.exists() or any(
        os.stat(p).st_mtime > target.stat().st_mtime for p in sources
    ):
        subprocess.run(
            [
                os.environ.get("CXX", "g++"),
                "-std=c++17",
                "-DNDEBUG",
                "-O3",
                "-march=native",
                "-fPIC",
                "-shared",
                "-fopenmp",
                "-fno-math-errno",
            ]
            + [p for p in sources if p.endswith(".cpp")]
            + ["-o", str(target)],
            check=True,
        )
    return ct.CDLL(str(target.resolve()))


def data():
    return np.loadtxt("data/spoc/mining/candidates.txt")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=1827)
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--output", default="edges.bin")
    p.add_argument("--limits", type=float, nargs=3, default=[21.0, 29.0, 24.0])
    p.add_argument("--inc", type=float, default=0.092)
    p.add_argument("--mass", type=float, default=0.5)
    a = p.parse_args()
    f = build("_edges", ["edges.cpp", "physics.h"]).make_edges
    f.restype = ct.c_longlong
    f.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_int, ct.c_int] + [ct.c_double] * 5
    x = data()
    count = f(
        x.ctypes.data, os.fsencode(a.output), a.jobs, a.days, *a.limits, a.inc, a.mass
    )
    if count <= 0:
        raise RuntimeError("No arcs generated. Check output path and parameters.")
