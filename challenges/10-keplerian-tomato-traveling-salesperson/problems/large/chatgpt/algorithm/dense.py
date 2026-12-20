"""Plan a dense orbital band by tracking unwrapped phase as targets drift."""

from pathlib import Path
import ctypes as C
import numpy as np
import timing as T

lib = None


def solve(ids, prev, t, width=5, starts=12, branches=3, level=0, aggression=1.0):
    """Call timing.setup(name) first. prev=None gives a free start and no entry leg.

    Level -2 uses a direct near-neighbor Lambert solve before falling back
    to the general waiting-time search. Levels 0 and above always use the
    general search. Width controls the number of paths kept per entry.
    """
    global lib
    if lib is None:
        I, P, D = C.c_int, C.c_void_p, C.c_double
        lib = C.CDLL(str(Path(__file__).resolve().with_name("dense_kernel.so")))
        lib.run_dense.argtypes = [I, P, D, I, P, I, D, I, I, I, I, D, P, P, P]
        lib.run_dense.restype = I
    ids = np.ascontiguousarray(ids, dtype=np.int32)
    order = np.empty_like(ids)
    deps = np.empty(len(ids))
    tofs = np.empty(len(ids))
    if prev is None:
        prev = -1
    ok = lib.run_dense(
        len(T.A),
        T.A.ctypes.data,
        T.minimum,
        len(ids),
        ids.ctypes.data,
        int(prev),
        float(t),
        width,
        starts,
        branches,
        level,
        aggression,
        order.ctypes.data,
        deps.ctypes.data,
        tofs.ctypes.data,
    )
    if not ok:
        raise ValueError("No valid path across dense cluster")
    return order.tolist(), deps[int(prev < 0) :], tofs[int(prev < 0) :]
