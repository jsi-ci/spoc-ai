"""Re-run the search families. Each starts from its saved parent states.
The original runs overlapped. Re-running them serially changes interleaving.
"""

from pathlib import Path
import numpy as np
from search import wave
from evaluate import decode
from soft import refine, decode_soft
from neighborhoods import lns
from functools import partial

wide_lns = partial(lns, wide=True)
from diversify import diverse
from islands import islands


def portfolio(log, root, rounds=None):
    records = root / "records"

    def cap(n):
        return min(rounds, n) if rounds else n

    def load(starts):
        return [(str(records / (f + ".txt")), i) for f, i in starts]

    def normal(name, fn, *args):
        f = name + ".txt"
        fn(*args)
        decode(log, [f])

    for k in (27, 28, 29):
        f = f"wave{k}"
        normal(f, wave, k, 8200, 60000, cap(24), k, f + ".txt")
    for s, size, steps in [
        (3, 4500, 75000),
        (10, 6400, 75000),
        (13, 14500, 55000),
        (14, 10300, 60000),
        (16, 2600, 85000),
    ]:
        f = f"w28_{s}"
        prefix = np.loadtxt(root / "partial" / f"seed28-{s}.txt", dtype=int)
        normal(f, wave, 28, size, steps, cap(24), s, f + ".txt", prefix)
    # During the original run some parents were still being produced. Use
    # their entire saved pools here in order to remove timing dependencies.
    for k, s, steps in [(28, 1, 36000), (28, 2, 36000), (27, 3, 46000)]:
        files = sorted(records.glob(f"w*{k}*.txt"))
        f = f"i{k}_{s}"
        normal(f, islands, k, files, s, f + ".txt", cap(64), steps)
    for s, fixed in [
        (4, [2177, 3883]),
        (5, [2177]),
        (6, [119649, 119908, 120207]),
        (7, [2154, 125056, 130332]),
        (8, []),
    ]:
        f = f"d27_{s}"
        normal(f, diverse, 27, s, f + ".txt", cap(68), 50000, fixed)
    for k, s, steps, n, proposals in [
        (28, 1, 36000, 36, [("w28_13", 7), ("w28_10", 5), ("wave28", 19), ("w28_16", 3)]),
        (28, 2, 40000, 36, [("w28_13", 7), ("w28_14", 20), ("w28_16", 3)]),
        (27, 3, 57000, 48, [("i27_3", 12), ("wave27", 17), ("i27_3", 0)]),
    ]:
        f = f"s{k}_{s}.txt"
        refine(k, load(proposals), s, f, cap(n), steps)
        decode_soft(log, [f])
    for k, s, proposals in [
        (28, 11, [("w28_14", 20), ("w28_10", 5), ("w28_13", 7), ("wave28", 19)]),
        (27, 12, [("i27_3", 12), ("wave27", 17), ("d27_4", 10), ("d27_7", 2)]),
        (27, 22, [("d27_4", 13), ("i27_3", 12), ("d27_5", 67)]),
        (27, 23, [("d27_4", 13), ("i27_3", 12), ("d27_5", 67)]),
        (28, 24, [("w28_14", 20), ("w28_13", 7), ("w28_10", 5)]),
    ]:
        f = ("n" if s < 20 else "z") + f"{k}_{s}"
        normal(
            f,
            lns if s < 20 else wide_lns,
            k,
            s,
            cap(68 if s < 20 else 65),
            f + ".txt",
            load(proposals),
        )
    from patch_mip import patches

    for k, s, proposals in [
        (27, 32, [("d27_4", 13), ("z27_22", 40), ("i27_3", 12)]),
        (27, 33, [("d27_4", 13), ("z27_22", 40), ("i27_3", 12)]),
        (28, 34, [("s28_2", 9), ("w28_14", 20), ("w28_10", 5)]),
    ]:
        f = f"m{k}_{s}.txt"
        patches(k, s, cap(36), f, load(proposals))
        decode_soft(log, [f])
