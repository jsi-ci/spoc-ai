"""Scan a wider set of wait times for high-to-high transfers."""

import ctypes as C
from pathlib import Path
import timing as t
import sm_dp

t.start()
x = t.setup("small")
lib = C.CDLL(str(Path(__file__).with_name("smlong.so").resolve()))
lib.sm_init.argtypes = [t.I, t.P]
lib.sm_init.restype = None
lib.sm_init(49, x.ctypes.data)
lib.sm_leg.argtypes = [t.I, t.I, t.D, t.I, t.P]
lib.sm_leg.restype = None


def solve(i, j, u, level):
    if abs(x[i, 0] - x[j, 0]) > 5e6 or x[i, 0] < 1e7 or level >= 10:
        return t.leg(i, j, u, level)
    r = (t.D * 2)()
    lib.sm_leg(i, j, u, level, r)
    return r[:]


sm_dp.leg = solve
solver = sm_dp.Search(x, 1, 112.0, 0.51)
solver.method = "small-long-wait"
solver.search()
