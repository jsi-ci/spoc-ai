"""Enumerate prefix permutations with a fixed suffix and anneal individual cuts."""

from windows import load
import numpy as np
from itertools import permutations
import random
import ctypes as ct
import sys
import time
from pathlib import Path


def sweep(lib, bases, seed, steps, iterations, temp, ncuts):
    r = random.Random(seed)
    lib.fixed.argtypes = lib.anneal.argtypes
    lib.fixed.restype = ct.c_double
    out = np.empty(23, dtype=np.int32)
    for base in bases:
        inp = np.ascontiguousarray(base, dtype=np.int32)
        val = lib.fixed(
            r.randrange(2**31),
            steps,
            iterations,
            temp,
            0.0006,
            r.uniform(3.35, 4.65),
            inp.ctypes.data,
            out.ctypes.data,
            ncuts,
        )
        yield val, tuple(map(int, out))


def run(index, workers, path, templates, seed=6098):
    lib = load()
    r = random.Random(seed)
    perm = list(permutations(sorted(templates[0][:8])))
    r.shuffle(perm)
    bases = [p + r.choice(templates)[8:] for p in perm[index::workers]]
    st = time.monotonic()
    with Path(path).open("w", buffering=1) as f:
        for j, (steps, iters, temp, pct) in enumerate(
            [
                (115, 6, 0.037, 0.070),
                (620, 10, 0.025, 0.19),
                (3200, 14, 0.019, 0.24),
                (9200, 22, 0.012, 0.4),
            ]
        ):
            res = sorted(
                sweep(
                    lib,
                    bases,
                    seed + index + 10 * j,
                    steps,
                    iters,
                    temp,
                    7 if j == 0 else 8,
                ),
                reverse=True,
            )
            print(
                index, j, round(time.monotonic() - st, 3), len(res), res[0], flush=True
            )
            bases = [row for _, row in res[: max(5, int(len(res) * pct))]]
            for score, row in res[: min(len(bases), 200)]:
                print(*row, score, file=f)


if __name__ == "__main__":
    from refine import top

    index, n, path, *files = sys.argv[1:]
    if not Path("search.so").exists():
        from solve import compile_kernel

        compile_kernel()
    run(
        int(index),
        int(n),
        path,
        [row for row, val in top(files, 10) if row[8:12] == (1, 8, 12, 5)],
    )
