"""Reassign transition vertices to adjacent high groups and rescore links."""

import stages as s
from stages import load, tofile, merge, polish, block, stats, Prefix, top
from multiprocessing import Pool


def one(arg):
    z, dirn, sweep, seed = arg
    # move an arbitrary subset of ring boundary targets across each interface
    a, b, c = dirn
    high = s.h
    pre = list(high[:a]) + list(
        high[a:b][[i for i in range(b - a) if (sweep >> i) & 1]]
    )
    gap = [i for i in high[a:c] if i not in pre]
    prior = load("low")
    p = block(pre, prior, 290, 7, 0, 0, seed, False, False, 0.45, 0.27)
    if not p:
        return []
    q = block(gap, p, 90, 9, 10, 0, seed, False, True, 0.85, 0.0)
    r = [polish(u, 1) for u in top(q, 3)]
    print(dirn, sweep, stats(r), flush=True)
    return r


def two(arg):
    pivot, left, right, seed = arg
    a = load("first")
    prior = []
    # Remove the last one/two nodes where allowed by that partial route.
    for p in a:
        if set(p.ids[: 20 + pivot]) == set(s.h[:pivot]) | set(s.l[0]):
            prior.append(
                Prefix(
                    p.ids[: 20 + pivot],
                    p.dep[: 20 + pivot],
                    p.tof[: 20 + pivot],
                    p.spare,
                )
            )
    if not prior:
        return []
    lo = block(s.l[1], top(merge(prior), 2), 110, 4, 0, 0, seed)
    ext = [j for j in range(71, 75) if right & (1 << (j - 71))]
    base = [j for j in range(pivot, 71) if not (j < 50 and left & (1 << (j - pivot)))]
    mid = s.h[base + ext]
    link = [j for j in s.h[pivot:96] if j not in mid]
    q = block(mid, lo, 320, 7, 0, 0, seed, False, False, 0.52, 0.25)
    if not q:
        return []
    r = block(link, q, 130, 9, 10, 0, seed, False, True, 0.9, 0.0)
    z = [polish(u, 1) for u in top(r, 4)]
    print(pivot, left, right, stats(z), flush=True)
    return z


def three(arg):
    k, seed = arg
    prior = load("middleVar")
    first = [m for m in range(96, 100) if k & (1 << (m - 96))]
    last = [m for m in range(96, 121) if m not in first]
    p = block(s.h[first], prior, 100, 6, 0, 1, 1, False, True) if first else prior
    if not p:
        return []
    q = block(s.h[last], p, 400, 7, 0, 0, seed, False, False, 0.8, 0.25)
    r = [polish(u, 1) for u in top(q, 5)]
    print(k, stats(r), flush=True)
    return r


if __name__ == "__main__":
    s.init()
    with Pool(6, initializer=s.init) as pool:
        a = pool.map(
            one,
            [
                (0, (21, 25, 47), k, 6 + k)
                for k in range(1, 16)
                if k not in (1, 3, 7, 15)
            ],
        )
        p = tofile(a + [load("first")], "first")
        a = pool.map(two, [(47, 0, k, k + 11) for k in range(16)])
        q = tofile(a + [load("middleAcc")], "middleVar")
        zz = pool.map(three, [(k, k + 20) for k in range(16)])
        v = tofile(zz + [load("highend")], "lastVar")
    s.tail((v, 550, "boundary-subsets", 7))
