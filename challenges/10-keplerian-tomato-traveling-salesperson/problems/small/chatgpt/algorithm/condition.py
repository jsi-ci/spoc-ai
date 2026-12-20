"""Generate high-ring orders by searching back from a desired exit."""

from limits import back
import stages as s
from stages import block, Prefix, stats, tofile, load, top, merge, polish
from multiprocessing import Pool
import timing as T


def approach(args):
    n, goal, exitid = args
    back(goal)
    p = block(
        [i for i in s.h[:n] if i != exitid],
        [Prefix([exitid], [0.0], [0.0], True)],
        520,
        7,
        0,
        0,
        2,
        False,
        False,
        0.55,
        0.3,
    )
    print(n, goal, exitid, "back to", round(goal - p[0].t, 4), p[0].last, flush=True)
    s.init()
    prior = load("low")
    choices = []
    for a in p[:10]:
        q = min(
            (u.add(a.last, T.leg(u.last, a.last, u.t, 1)) for u in prior),
            key=lambda v: v.t,
        )
        for j in a.ids[-2::-1]:
            q = q.add(j, T.leg(q.last, j, q.t, 1))
        choices.append(q)
    print("forward", n, goal, exitid, stats(choices), flush=True)
    r = block(s.h[n:47], merge(choices), 120, 9, 10, 0, 1, False, True, 0.85, 0.0)
    return [polish(u, 1) for u in top(r, 4)]


if __name__ == "__main__":
    s.init()
    with Pool(6, initializer=s.init) as pool:
        z = pool.map(
            approach,
            [
                (n, goal + v, t)
                for n, goal, t in [(23, 18.9, 107), (24, 20.7, 45), (23, 19.5, 118)]
                for v in [0, 0.45, 0.95, 1.48]
            ],
        )
        tofile(z + [load("first")], "early")
