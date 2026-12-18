"""Generate a sparse time-dependent adjacency list in parallel."""

import argparse
import ctypes as ct
import os

from edges import build, data

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=1827)
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--output", default="dense.bin")
    p.add_argument("--limits", type=float, nargs=3, default=[18.0, 25.5, 21.0])
    p.add_argument("--inc", type=float, default=0.175)
    p.add_argument("--mass", type=float, default=0.42)
    p.add_argument("--minfuel", type=float, default=0.26)
    p.add_argument("--price", type=float, default=0.00345)
    p.add_argument("--every", type=int, default=1)
    a = p.parse_args()
    f = build("_dense", ["dense.cpp", "physics.h"]).generate
    f.restype = ct.c_longlong
    f.argtypes = (
        [ct.c_void_p, ct.c_char_p, ct.c_int, ct.c_int] + [ct.c_double] * 7 + [ct.c_int]
    )
    x = data()
    count = f(
        x.ctypes.data,
        os.fsencode(a.output),
        a.jobs,
        a.days,
        *a.limits,
        a.inc,
        a.mass,
        a.minfuel,
        a.price,
        a.every,
    )
    if count <= 0:
        raise RuntimeError("No arcs generated. Check output path and parameters.")
