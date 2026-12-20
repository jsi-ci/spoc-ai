"""Small typed interface to the leg generator. All scoring is done in Python."""

import ctypes as C
import os
import subprocess
from pathlib import Path

import numpy as np

from esa import EARTH_RADIUS, MU_TRAPPIST, G, elements, masses, udp

src = Path(__file__).with_name("orbits.cpp")
libfile = src.with_suffix(".so")
if not libfile.exists() or src.stat().st_mtime > libfile.stat().st_mtime:
    subprocess.run(
        [
            os.getenv("CXX", "g++"),
            "-std=c++17",
            "-O3",
            "-march=native",
            "-fPIC",
            "-shared",
            str(src),
            "-o",
            str(libfile) + ".tmp",
        ],
        check=True,
    )
    Path(str(libfile) + ".tmp").replace(libfile)
lib = C.CDLL(str(libfile))
D = np.ctypeslib.ndpointer(np.float64, 1, flags="C_CONTIGUOUS")
I = np.ctypeslib.ndpointer(np.int32, 1, flags="C_CONTIGUOUS")
lib.setup.argtypes = [D, C.c_double, C.c_double, C.c_double]
lib.setup.restype = None
lib.setup(
    np.column_stack([elements, G * masses]).flatten(),
    MU_TRAPPIST,
    EARTH_RADIUS,
    udp.R_START,
)
lib.generate.argtypes = [D, I, C.c_int, C.c_int, C.c_double, D, I]
lib.generate.restype = C.c_int


def generate(params, order, width=8, phases=2, cutoff=1e10):
    out = np.empty(34)
    stats = np.zeros(6, dtype=np.int32)
    ok = lib.generate(
        np.ascontiguousarray(params, dtype=float),
        np.ascontiguousarray(order, dtype=np.int32),
        width,
        phases,
        cutoff,
        out,
        stats,
    )
    return (out if ok else None), stats


lib.decode.argtypes = [D, D, D]
lib.decode.restype = C.c_int
lib.correct.argtypes = [D, D, D, D, D]
lib.correct.restype = C.c_int


def decode(params, x):
    info = np.empty(24)
    if lib.decode(params, x, info):
        return info


def correct(params, x, info):
    g = np.full(6, -1.0)
    out = np.empty(34)
    ok = lib.correct(params, x, info, g, out)
    return g, (out if ok == 1 else None)


lib.anchor.argtypes = [D]
lib.anchor.restype = C.c_int


def anchor(params):
    q = np.array(params, dtype=float)
    return q.tolist() if lib.anchor(q) else None
