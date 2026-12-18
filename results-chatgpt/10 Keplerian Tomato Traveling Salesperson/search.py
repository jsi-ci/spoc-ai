"""Blockwise beam search with a separately budgeted fast maneuver."""

import time
import numpy as np
import timing as T
from dataclasses import dataclass
from argparse import ArgumentParser


@dataclass
class Prefix:
    ids: list
    dep: list
    tof: list
    spare: bool

    @property
    def t(self):
        return self.dep[-1] + self.tof[-1] if self.dep else 0.0

    @property
    def last(self):
        return self.ids[-1] if self.ids else -1

    def add(self, i, dt, ex=False):
        d, f = dt
        return Prefix(
            self.ids + [i], self.dep + [d], self.tof + [f], self.spare and not ex
        )

    def save(self, name, tag):
        return T.record(name, self.ids, self.dep[1:], self.tof[1:], tag)


def block(
    ids,
    prior,
    width=40,
    branch=4,
    chain=0,
    level=0,
    seed=1,
    final=False,
    special=False,
    weight=1.0,
    noise=0.0,
):
    ids = np.ascontiguousarray(ids, dtype=np.int32)
    n = len(ids)
    assert 0 < n <= 256
    inp = np.array([(p.last, p.t, p.spare) for p in prior], np.float64)
    par = np.array([width, branch, chain, level, seed, final, special], np.int32)
    opts = np.array([weight, noise], np.float64)
    out = np.zeros((2 * width, 3 + 3 * n))
    f = T.K.block
    f.argtypes = [T.I, T.P, T.I, T.P, T.P, T.P, T.P]
    f.restype = T.I
    r = f(
        n,
        ids.ctypes.data,
        len(inp),
        inp.ctypes.data,
        par.ctypes.data,
        opts.ctypes.data,
        out.ctypes.data,
    )
    results = []
    for row in out[:r]:
        parent = prior[int(row[0])]
        a = row[3:].reshape(-1, 3)
        if final:
            a = a[:-1]
        pref = Prefix(
            parent.ids + a[:, 0].astype(int).tolist(),
            parent.dep + a[:, 1].tolist(),
            parent.tof + a[:, 2].tolist(),
            bool(row[1]),
        )
        results.append((pref, int(row[-3])) if final else pref)
    return results


def parts(x, reverse=False, cut=0.04, shift=0):
    # Low shells, dense high groups, and inclinations between dense groups.
    inc = x[:, 2]
    low = x[:, 0] < 1e7
    H = []
    L = []
    C = []
    for k in range(3):
        center = np.pi * 0.5 * k
        L.append(np.flatnonzero(low & (abs(inc - center) < 0.04)))
        H.append(np.flatnonzero(~low & (abs(inc - center) < cut)))
        if k < 2:
            q = np.flatnonzero(
                ~low & (inc >= center + cut) & (inc <= center + np.pi * 0.5 - cut)
            )
            C.append(q[np.argsort(inc[q])])
    if reverse:
        L = L[::-1]
        H = H[::-1]
        C = [q[::-1] for q in C[::-1]]
    blocks = [L[0], H[0], C[0], H[1], L[1], C[1], H[2], L[2]]
    if shift:
        blocks[3], blocks[4] = blocks[4], blocks[3]
    assert sorted(np.concatenate(blocks)) == list(range(len(x)))
    return blocks


def refine(p, level=1):
    """Retain the previous feasible upper bound on every link."""
    import importlib

    udp = importlib.import_module(
        {181: "medium", 1051: "large", 49: "small"}[len(p.ids)]
    ).udp
    q = Prefix(p.ids[:1], [0.0], [0.0], True)
    for k, j in enumerate(p.ids[1:], 1):
        i = q.last
        v = udp.compute_transfer(i, j, p.dep[k], p.tof[k])
        ex = v > 100 and abs(T.A[i, 0] - T.A[j, 0]) < 5e6
        d, u = p.dep[k], p.tof[k]
        for a in range(level + 1):
            t, f = T.leg(i, j, q.t, a + 10 * ex)
            if t + f < d + u:
                d, u = t, f
        q = q.add(j, (d, u), ex)
    return q


def run(
    name,
    rev=0,
    flip=0,
    w=25,
    cw=50,
    lv=-1,
    branch=4,
    wt=1.0,
    noise=0.0,
    seed=1,
    cut=0.04,
    sp=1,
    polish=1,
    finals=2,
    **kw,
):
    T.start()
    st = time.monotonic()
    x = T.setup(name)
    tag = f"beam-r{rev}f{flip}-w{w}c{cw}-b{branch}l{lv}-p{sp}-s{seed}-h{wt}n{noise}-a{cut}"
    blocks = parts(x, rev, cut, flip)
    prior = [Prefix([], [], [], bool(sp))]
    for b, ids in enumerate(blocks):
        chain = b in (2, 5)
        terminal = b == 7
        W = cw if chain else w
        prior = block(
            ids,
            prior,
            W,
            branch if not chain else (9 if name == "medium" else 10),
            (8 if name == "medium" else 17) if chain else 0,
            lv,
            seed + b,
            terminal,
            chain and sp and (sp == 1 or sp == b),
            wt,
            noise,
        )
        if not prior:
            print("empty", b)
            return
        if not terminal:
            print(
                b,
                len(ids),
                len(prior),
                [
                    round(min([p.t for p in prior if p.spare == a] or [999]), 4)
                    for a in [True, False]
                ],
                round(time.monotonic() - st, 2),
                flush=True,
            )
    for p, j in prior[:finals]:
        dt = T.leg(p.last, j, p.t, 1 + 10 * p.spare)
        if dt[0] > 1e5:
            continue
        p = p.add(j, dt, p.spare)
        val = p.save(name, tag)
        print("raw", val, round(time.monotonic() - st, 2), flush=True)
        if polish and val < 1e6:
            q = refine(p, polish)
            print(
                "polished",
                q.save(name, tag + "-ref" + str(polish)),
                round(time.monotonic() - st, 2),
                flush=True,
            )


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("name", choices=["medium", "large"])
    import inspect

    for k, v in inspect.signature(run).parameters.items():
        if v.default != inspect.Parameter.empty:
            parser.add_argument("--" + k, type=type(v.default), default=v.default)
    run(**vars(parser.parse_args()))
