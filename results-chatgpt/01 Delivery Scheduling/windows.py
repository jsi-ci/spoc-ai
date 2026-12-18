"""Generate partial schedule proposals using a compiled numerical kernel."""

import ctypes as ct
import json
import random
import time
from pathlib import Path
import numpy as np


def load(kernel="search.so"):
    raw = json.loads(Path("data/spoc/scheduling/candidates.txt").read_text())
    rows = np.array(
        [
            (int(i), int(j), round(t * 1000), a, b, c)
            for i, s in raw.items()
            for j, v in s.items()
            for t, a, b, c in v[:7]
        ],
        dtype="d",
    )
    lib = ct.CDLL(str(Path(kernel).resolve()))
    lib.init(ct.c_void_p(rows.ctypes.data), len(rows))
    lib.anneal.argtypes = (
        [ct.c_int] * 3 + [ct.c_double] * 3 + [ct.c_void_p] * 2 + [ct.c_int]
    )
    lib.anneal.restype = ct.c_double
    return lib


def anneal(
    lib,
    seed,
    steps=25000,
    iters=14,
    start=0.15,
    stop=0.0015,
    mix=0.0,
    base=None,
    stride=1000,
):
    out = np.empty((steps // stride, 24), dtype=np.int32)
    inp = np.ascontiguousarray(base, dtype=np.int32) if base is not None else None
    lib.anneal(
        seed,
        steps,
        iters,
        start,
        stop,
        mix,
        inp.ctypes.data if inp is not None else None,
        out.ctypes.data,
        stride,
    )
    return out


def worker(index, seed, rounds, folder, version=1):
    r = random.Random(seed)
    lib = load()
    pool = {}
    t = time.monotonic()
    with open(Path(folder) / f"pool{index}.txt", "a", buffering=1) as f:
        for j in range(rounds):
            mix = r.choice([0.0, 0.0, 0.04, 0.10, 0.18])
            if version == 2:
                mix = r.uniform(1.25, 2.7)
            base = None
            if j > 4 and r.random() < 0.54:
                parents = sorted(pool.values(), key=lambda z: -z[-1])[:10]
                base = r.choice(parents)[:23]
            param = dict(
                steps=r.choice([12000, 24000, 40000]),
                iters=r.choice([9, 14, 20]),
                start=r.uniform(0.015, 0.07)
                if base is not None
                else r.uniform(0.08, 0.2),
                stop=0.0007,
                mix=mix,
                base=base,
            )
            res = anneal(lib, r.randrange(2**31), **param)
            for x in res[-10:]:
                order = tuple(x[:12])
                if order not in pool or pool[order][-1] < x[-1]:
                    pool[order] = x
                    print(*x[:23], x[-1] / 1e6, file=f)
            print(
                index,
                j,
                round(time.monotonic() - t, 2),
                mix,
                max(res[:, -1]) / 1e6,
                max(v[-1] for v in pool.values()) / 1e6,
                flush=True,
            )


def adaptive(index, seed, rounds, folder, seeds, kernel="search.so"):
    r = random.Random(seed)
    lib = load(kernel)
    pool = {row[:12]: (value, row) for row, value in reversed(seeds)}
    t = time.monotonic()
    with open(Path(folder) / f"adaptive{index}.txt", "a", buffering=1) as f:
        for j in range(rounds):
            mix = r.uniform(3.1, 4.9)
            base = None
            if pool and r.random() < 0.77:
                parents = sorted(pool.values(), reverse=True)
                m = r.choice([3, 8, 25, 60])
                base = r.choice(parents[:m])[1]
            param = dict(
                steps=r.choice([10000, 16000, 22000, 36000]),
                iters=r.choice([10, 14, 20]),
                start=r.uniform(0.01, 0.06)
                if base is not None
                else r.uniform(0.065, 0.15),
                stop=0.00035,
                mix=mix,
                base=base,
            )
            res = anneal(lib, r.randrange(2**31), **param)
            for x in res[-8:]:
                order = tuple(x[:12])
                val = x[-1] / 1e6
                if order not in pool or pool[order][0] < val:
                    pool[order] = (val, tuple(x[:23]))
                print(*x[:23], val, file=f)
            print(
                index,
                j,
                round(time.monotonic() - t, 2),
                mix,
                max(res[:, -1]) / 1e6,
                max(v[0] for v in pool.values()),
                flush=True,
            )
