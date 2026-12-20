"""Fast independent screening of prograde, zero-revolution transfers.

The official ESA UDP is the authority for scoring. The routines here only
compute individual transfer costs and their derivatives for the optimizer.
"""

import ctypes as ct
import os
import subprocess
from pathlib import Path

import numpy as np

_root = Path(__file__).resolve().parent
_libpath = _root / "_physics.so"
if not _libpath.exists() or any(
    (_root / name).stat().st_mtime_ns > _libpath.stat().st_mtime_ns
    for name in ("physics.h", "physics.cpp")
):
    tmp = _libpath.with_suffix(".so." + str(os.getpid()))
    subprocess.run(
        [
            os.environ.get("CXX", "g++"),
            "-O3",
            "-march=native",
            "-std=c++17",
            "-fno-math-errno",
            "-fPIC",
            "-shared",
            str(_root / "physics.cpp"),
            "-o",
            str(tmp),
        ],
        check=True,
    )
    tmp.replace(_libpath)
_lib = ct.CDLL(str(_libpath))
_lib.belt_init.argtypes = [ct.c_int, ct.c_void_p]
_lib.belt_init.restype = None
_lib.belt_dv.argtypes = [ct.c_int] + [ct.c_void_p] * 6
_lib.belt_dv.restype = None
_data = np.loadtxt(_root / "data/spoc/mining/candidates.txt")
assert _data.shape == (10000, 9)
_lib.belt_init(len(_data), _data.ctypes.data)


def _cost(ids, dep, arr, deriv):
    ids = np.ascontiguousarray(ids, np.int32).ravel()
    dep = np.ascontiguousarray(dep, np.float64).ravel()
    arr = np.ascontiguousarray(arr, np.float64).ravel()
    if not (len(ids) - 1 == len(dep) == len(arr)):
        raise ValueError(
            "Provide one more asteroid ID than departure or arrival times."
        )
    if ids.min() < 0 or ids.max() >= len(_data):
        raise IndexError("Asteroid index out of bounds.")
    value = np.empty_like(dep)
    if deriv:
        ddep = np.empty_like(dep)
        darr = np.empty_like(dep)
    _lib.belt_dv(
        len(dep),
        ids.ctypes.data,
        dep.ctypes.data,
        arr.ctypes.data,
        value.ctypes.data,
        ddep.ctypes.data if deriv else None,
        darr.ctypes.data if deriv else None,
    )
    return (value, ddep, darr) if deriv else value


def dv(ids, dep, arr):
    """Return delta-v in m/s between consecutive IDs for times in days."""
    return _cost(ids, dep, arr, False)


def derivatives(ids, dep, arr):
    """Return (delta-v, departure derivative, arrival derivative), m/s and m/s/day."""
    return _cost(ids, dep, arr, True)
