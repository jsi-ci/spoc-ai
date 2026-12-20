"""Variable partitions for Medium. Merge compatible prefixes between sweeps."""

from search import block, Prefix
import timing as T
import numpy as np
import os
import json, multiprocessing, sys


def init():
    global h, l, x
    x = T.setup("medium")
    h = np.array([i for i in np.argsort(x[:, 2]) if x[i, 0] > 1e7], np.int32)
    l = np.array([i for i in np.argsort(x[:, 2]) if x[i, 0] < 1e7], np.int32).reshape(
        3, 20
    )


def merge(pool):
    out = {}
    for p in pool:
        k = (p.last, p.spare)
        if k not in out or p.t < out[k].t:
            out[k] = p
    return sorted(out.values(), key=lambda z: z.t)


def polish(p, q=1):
    from medium import udp

    r = Prefix(p.ids[:1], [0.0], [0.0], True)
    for k, j in enumerate(p.ids[1:], 1):
        i = r.last
        d = p.dep[k]
        u = p.tof[k]
        ex = abs(x[i, 0] - x[j, 0]) < 5e6 and udp.compute_transfer(i, j, d, u) > 100
        for a in range(q + 1):
            t, f = T.leg(i, j, r.t, a + 10 * ex)
            if t + f < d + u:
                d, u = t, f
        r = r.add(j, (d, u), ex)
    return r


def stats(prior):
    return [
        round(float(min((p.t for p in prior if p.spare == a), default=999)), 5)
        for a in [True, False]
    ]


def top(prior, k):
    return [p for a in [True, False] for p in [z for z in prior if z.spare == a][:k]]


def job(args):
    groups, prior, w, branch, wt, noise, seed, level, ret = args
    for a, b, style in groups:
        if style == "L":
            prior = block(
                l[a],
                top(prior, 4),
                min(w, 150),
                5,
                0,
                0,
                seed,
                False,
                False,
                1.0,
                noise,
            )
        elif style == "C":
            prior = block(
                h[a:b], prior, 115, 9, 10, level, seed, False, True, 1.0, noise
            )
        elif style == "H":
            prior = block(h[a:b], prior, w, branch, 0, 0, seed, False, False, wt, noise)
        if not prior:
            break
    z = [polish(p, 1) for p in top(prior, ret)]
    print(groups, w, seed, stats(prior), stats(z), flush=True)
    return z


def tofile(results, key):
    pool = merge([p for z in results for p in z])
    print(key, len(pool), stats(pool), flush=True)
    assert pool
    (T.OUT / (key + ".prefix")).write_text(
        json.dumps([vars(p) for p in pool], default=float)
    )
    return pool


def load(key):
    return [Prefix(**z) for z in json.loads((T.OUT / (key + ".prefix")).read_text())]


def tail(args):
    prior, w, tag, seed = args
    end = block(l[2], top(prior, 4), w, 6, 0, 0, seed, True, False, 1.0, 0.0)
    for p, j in end[:5]:
        p = p.add(j, T.leg(p.last, j, p.t, 1 + 10 * p.spare), p.spare)
        if p.save("medium", tag) < 1e6:
            q = polish(p, 1)
            q.save("medium", tag + "-ref1")
            print("tail", p.t, q.t, flush=True)


def main(phase, nproc=5):
    init()
    T.start()
    with multiprocessing.Pool(nproc, initializer=init) as pool:
        if phase == "start":
            p = tofile(
                pool.map(
                    job,
                    [
                        (
                            [(0, 0, "L")],
                            [Prefix([], [], [], True)],
                            150,
                            6,
                            1,
                            ns,
                            j,
                            0,
                            12,
                        )
                        for j, ns in enumerate([0.0, 0.16, 0.33])
                    ],
                ),
                "low",
            )
            g = [
                ([(0, a, "H"), (a, 47, "C")], p, w, br, wt, ns, j, 0, 5)
                for j, (w, br, wt, ns) in enumerate(
                    [(200, 7, 1.0, 0.0), (390, 8, 0.35, 0.3)]
                )
                for a in [22, 23, 24, 25, 26]
            ]
            tofile(pool.map(job, g), "first")
        if phase == "middle":
            p = load("first")
            g = [
                ([(1, 0, "L"), (47, b, "H"), (b, 96, "C")], p, w, 7, wt, ns, j, 0, 5)
                for j, (w, wt, ns) in enumerate([(200, 1.0, 0.0), (420, 0.5, 0.18)])
                for b in [71, 72, 73, 74, 75]
            ]
            tofile(pool.map(job, g), "middle")
        if phase == "end":
            p = load("middle")
            g = [
                (
                    [(96, b, "C"), (b, 121, "H")] if b > 96 else [(96, 121, "H")],
                    p,
                    w,
                    7,
                    wt,
                    ns,
                    j,
                    0,
                    6,
                )
                for j, (w, wt, ns) in enumerate([(210, 1.0, 0.0), (460, 0.5, 0.27)])
                for b in [96, 97, 98, 99, 100]
            ]
            z = tofile(pool.map(job, g), "highend")
            tail((z, 260, "variable-cuts", 1))


if __name__ == "__main__":
    for phase in sys.argv[1:]:
        main(phase, int(os.environ.get("WORKERS", 5)))
