"""Independent DP using one vertex per physical target, including low triplets."""

from pathlib import Path
import ctypes as C
import time
import timing as t
from sm_dp import Search, bits

t.start()
x = t.setup("small")
lib = C.CDLL(str(Path(__file__).with_name("smdirect.so").resolve()))
lib.init.argtypes = [t.P]
lib.init.restype = None
lib.init(x.ctypes.data)
lib.choices.argtypes = [C.c_uint64, t.I, t.I]
lib.choices.restype = C.c_uint64
lib.memsize.argtypes = []
lib.memsize.restype = C.c_uint64
full = (1 << 49) - 1
st = time.perf_counter()
front = {}
for i in range(49):
    mask = full ^ (1 << i)
    if lib.choices(mask, i, 5):
        front[mask, i, 5] = (0.0, (i,), (), ())

solver = Search(x, 1, 112.0, 0.51)
solver.method = "small-direct"
for layer in range(48):
    after = {}
    for (mask, i, k), prefix in front.items():
        for j in bits(lib.choices(mask, i, k)):
            todo = mask ^ (1 << j)
            mandatory = abs(x[i, 2] - x[j, 2]) >= 0.178 or abs(x[i, 0] - x[j, 0]) > 1e6
            for spend in range(int(mandatory), min(1, k) + 1):
                if lib.choices(todo, j, k - spend):
                    solver.update(
                        after, (todo, j, k - spend), solver.extend(prefix, j, spend)
                    )
    front = after
    print(
        layer + 2,
        len(front),
        solver.calls,
        solver.best,
        lib.memsize(),
        time.perf_counter() - st,
        flush=True,
    )
