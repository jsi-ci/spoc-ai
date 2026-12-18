"""Partial separator optimization on true twin classes, with a compiled inner loop."""

from collections import defaultdict
from functools import lru_cache
import ctypes as ct
from pathlib import Path
import subprocess
import numpy as np
from medium_core import anchors, sparse, g
from engine import bits, mask, eliminate


@lru_cache(None)
def kernel():
    path = Path(__file__).with_name("separator.cpp")
    lib = path.with_suffix(".so")
    if not lib.exists() or lib.stat().st_mtime < path.stat().st_mtime:
        subprocess.run(
            [
                "g++",
                "-O3",
                "-march=native",
                "-fPIC",
                "-shared",
                str(path),
                "-o",
                str(lib),
            ],
            check=True,
        )
    func = ct.CDLL(str(lib)).search
    vec = np.ctypeslib.ndpointer(np.int32, 1, flags="C_CONTIGUOUS")
    func.argtypes = [
        ct.c_int,
        ct.c_int,
        vec,
        vec,
        vec,
        ct.c_int,
        vec,
        ct.c_int,
        ct.c_int,
        ct.c_double,
    ]
    func.restype = None
    return func


class TwinGraph:
    def __init__(self):
        clusters = defaultdict(list)
        for v in sorted(sparse):
            clusters[frozenset(g[v] | {v})].append(v)
        self.groups = list(clusters.values())
        self.n = len(self.groups)
        self.groups += [[i] for i in anchors]
        idx = {i: j for j, c in enumerate(self.groups) for i in c}
        self.weight = np.array([len(q) for q in self.groups], np.int32)
        rows = [sorted({idx[i] for i in row}) for row in clusters]
        self.offset = np.cumsum([0] + list(map(len, rows)), dtype=np.int32)
        self.edges = np.array(sum(rows, []), np.int32)
        self.initial = np.array(
            sorted(range(self.n), key=lambda j: len(rows[j])), np.int32
        )

    def cut(self, size, seed, steps, start=None, temp=1.65):
        order = (self.initial if start is None else start).copy()
        kernel()(
            self.n,
            len(anchors),
            self.offset,
            self.edges,
            self.weight,
            size,
            order,
            seed,
            steps,
            temp,
        )
        return order

    def inside(self, order, size):
        return {v for j in order[:size] for v in self.groups[j]}


def grow(trial=0, steps=250000, stride=5, maximum=280):
    tw = TwinGraph()
    p = None
    for sz in range(5, maximum, stride):
        p = tw.cut(sz, trial * 1000 + sz, steps, p, 1.5 if trial % 2 else 1.05)
        yield tw.inside(p, sz)


def order_interior(interior):
    a = bits("medium").copy()
    live = mask(set(sparse) | set(anchors))
    order = []
    vset = set(interior)
    while vset:
        i = min(vset, key=lambda u: ((a[u] & live).bit_count(), u))
        live = eliminate(a, live, i)
        vset.remove(i)
        order.append(i)
    return order


@lru_cache(None)
def order_kernel():
    path = Path(__file__).with_name("order.cpp")
    lib = path.with_suffix(".so")
    if not lib.exists() or lib.stat().st_mtime < path.stat().st_mtime:
        subprocess.run(
            [
                "g++",
                "-O3",
                "-march=native",
                "-fPIC",
                "-shared",
                str(path),
                "-o",
                str(lib),
            ],
            check=True,
        )
    func = ct.CDLL(str(lib)).improve
    vec = np.ctypeslib.ndpointer(np.int32, 1, flags="C_CONTIGUOUS")
    func.argtypes = [
        ct.c_int,
        ct.c_int,
        vec,
        vec,
        vec,
        vec,
        ct.c_int,
        ct.c_int,
        ct.c_double,
        ct.c_double,
        ct.c_double,
        ct.c_int,
    ]
    func.restype = ct.c_int
    return func


def anneal(seq, seed, iters, t0=0.55, t1=0.015, beta=0.55, method=1):
    tw = TwinGraph()
    idx = {v: i for i, q in enumerate(tw.groups) for v in q}
    p = np.array(list(dict.fromkeys(idx[v] for v in seq)), np.int32)
    assert len(p) == tw.n
    w = order_kernel()(
        tw.n,
        len(tw.groups),
        tw.offset,
        tw.edges,
        tw.weight,
        p,
        seed,
        iters,
        t0,
        t1,
        beta,
        method,
    )
    return w, [v for i in p for v in tw.groups[i]]
