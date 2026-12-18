"""Generate several time windows for the departure from the polar cluster."""

import stages as s
import timing as T
from stages import Prefix, merge, stats, block, top, polish, tofile, load
from multiprocessing import Pool
from limits import back


def prep(left):
    z = [p for p in load("early") if p.spare == left]
    mid = block(s.l[1], z, 300, 6, 0, 0, 3, False, False, 0.5, 0.11)
    return [polish(p, 1) for p in mid]


def alt(args):
    n, exitid, goal, sp = args
    left = [p for p in load("polar") if p.spare == sp]
    if exitid < 0:
        q = block(s.h[47:n], left, 540, 8, 0, 0, 3, False, False, 0.5, 0.16)
        q = [polish(u, 1) for u in top(q, 12)]
    else:
        back(goal)
        p = block(
            [i for i in s.h[47:n] if i != exitid],
            [Prefix([exitid], [0.0], [0.0], sp)],
            415,
            6,
            0,
            0,
            3,
            False,
            False,
            0.65,
            0.16,
        )
        s.init()
        q = []
        for a in p[:8]:
            r = min(
                (u.add(a.last, T.leg(u.last, a.last, u.t, 1)) for u in left),
                key=lambda v: v.t,
            )
            for j in a.ids[-2::-1]:
                r = r.add(j, T.leg(r.last, j, r.t, 1))
            q.append(r)
        q = merge(q)
    if not q:
        return []
    r = block(s.h[n:96], q, 130, 10, 10, 0, 1, False, True, 0.85, 0.0)
    z = [polish(u, 1) for u in top(r, 5)]
    print(args, stats(q), stats(z), flush=True)
    return z


def finish(key):
    mid = load(key)
    out = []
    for i in [98, 96, 97]:
        g = ([(96, i, "C")] if i > 96 else []) + [(i, 121, "H")]
        out.extend(s.job((g, mid, 385, 7, 0.6, 0.18, i, 0, 8)))
    q = tofile([out], "last" + key)
    s.tail((q, 375, key, 6))


if __name__ == "__main__":
    s.init()
    with Pool(6, initializer=s.init) as pool:
        tofile(pool.map(prep, [True, False]), "polar")
        jobs = [(n, -1, 0, sp) for n in [71, 73, 74, 75] for sp in [True, False]]
        jobs += [
            (n, j, (88 if sp else 82) + dt, sp)
            for sp in [True, False]
            for n, j in [(74, 100), (74, 7), (73, 100), (75, 176), (75, 100)]
            for dt in [0.0, 1.4]
        ]
        a = pool.map(alt, jobs, chunksize=1)
        tofile(a + [load("middleVar")], "forward")
    finish("forward")
