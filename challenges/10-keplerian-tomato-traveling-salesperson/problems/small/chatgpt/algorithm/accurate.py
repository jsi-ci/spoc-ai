"""Focus high-precision search on the sparsest inclination ranges."""

import stages as s
from stages import Prefix, merge, tofile, load
import multiprocessing as mp


def init():
    s.init()


def second(args):
    a, b, w, left, noise, seed, lv = args
    prior = load("first")
    prior = [p for p in prior if p.spare == left]
    # Extract at the inclination where the ascent has cleared this cut.
    new = []
    for p in prior:
        split = 20 + a
        if set(p.ids[20:split]) == set(s.h[:a]):
            new.append(Prefix(p.ids[:split], p.dep[:split], p.tof[:split], p.spare))
    if not new:
        return []
    q = s.job(([(1, 0, "L"), (a, b, "H")], merge(new), w, 7, 0.8, noise, seed, 0, 9))
    if not q:
        return []
    z = s.job(([(b, 96, "C")], q, w, 9, 1, noise, seed, lv, 5))
    return z


def first(args):
    a, w, seed, level = args
    p = load("low")
    z = s.job(([(0, a, "H")], p, w, 8, 0.55, 0.3, seed, 0, 15))
    return s.job(([(a, 47, "C")], z, w, 9, 1.0, 0.0, seed, level, 6))


def end(k):
    z = s.load("middle" + k)
    out = []
    for i in [96, 97, 98]:
        pool = s.job(
            (
                ([(96, i, "C")] if i > 96 else []) + [(i, 121, "H")],
                z,
                390,
                7,
                0.55,
                0.16,
                i,
                0,
                6,
            )
        )
        out.extend(pool)
    s.tail((merge(out), 240, "accurate" + k, 1))


def run():
    init()
    with mp.Pool(6, initializer=init) as p:
        z = p.map(first, [(a, 350, 2, 1) for a in range(21, 27)])
        tofile(z + [load("first")], "first")
        z = p.map(
            second,
            [
                (a, b, 360, l, 0.12, 3, 1)
                for a, b in [(47, 74), (47, 75), (47, 71), (46, 74), (46, 75), (48, 74)]
                for l in [True, False]
            ],
        )
        tofile(z + [load("middle")], "middleAcc")
    end("Acc")


if __name__ == "__main__":
    run()
