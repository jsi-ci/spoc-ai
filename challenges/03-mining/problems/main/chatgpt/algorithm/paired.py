"""Simultaneous local rerouting on two disjoint sections of the same tour.

Each fragment may lose up to one unit of a material if its partner makes up
for that loss. Only mass upper bounds and bridge heuristics are used for
prioritization. Evaluate the resulting time-optimized proposals with ESA.
"""

from reroute import (
    _DAYS,
    _KIND,
    Log,
    Network,
    _solve,
    argparse,
    np,
    perf_counter,
    seeds,
)


def cap(ids):
    return np.bincount(_KIND[ids[1:]], weights=_DAYS[ids[1:]], minlength=4)[:3]


def pairs(nets, base, j, rng, width, depth, seen):
    n = len(base[0])
    capacity = cap(base[0])
    u = rng.uniform
    params = np.array(
        [
            1.0,
            u(1.09, 1.52),
            u(0.81, 1.18),
            u(0.50, 0.66),
            u(0.49, 0.74),
            u(0.1, 2.0),
            u(2.0, 6.0),
        ]
    )
    proposals = {}
    for net in nets:
        candidates = net.fragments(
            base, j - 1.0, params, rng.integers(2**30), width, depth, limit=800
        )
        for merit, prop, (orientation, L, R) in candidates:
            if orientation == "b":
                L, R = max(0, n - 1 - R), n - 1 - L
            key = tuple(prop[0])
            if key not in proposals or merit > proposals[key][0]:
                proposals[key] = (
                    merit,
                    prop,
                    L,
                    min(n - 1, R),
                    cap(prop[0]) - capacity,
                )
    if not proposals:
        return
    q = sorted(proposals.values(), key=lambda z: -z[0])
    left = np.array([p[2] for p in q])
    right = np.array([p[3] for p in q])
    bonus = np.array([p[0] for p in q])
    delta = np.array([p[4] for p in q])
    gain = bonus[:, None] + bonus
    gain += rng.normal(0.0, 2.5, size=gain.shape)
    valid = right[:, None] < left
    for i, extra in enumerate(capacity - 30 * j):
        change = delta[:, i, None] + delta[:, i]
        valid &= change + extra > 1e-5
        gain -= 0.07 * np.abs(change)
    # Favor compensating exchanges that would be eliminated individually.
    bad = np.any(capacity + delta < 30 * j, axis=1)
    gain += 5.0 * (bad[:, None] | bad)
    a, b = np.nonzero(valid)
    visits = {}
    for index in np.argsort(-gain[a, b]):
        _, p, L, R, _ = q[a[index]]
        _, s, U, V, _ = q[b[index]]
        label = (L, R, U, V)
        if visits.get(label, 0) >= 3:
            continue
        route = tuple(np.r_[x[: len(x) - n + U], y[U:]] for x, y in zip(p, s))
        key = tuple(route[0])
        if key in seen or len(key) != len(set(key)):
            continue
        seen.add(key)
        visits[label] = visits.get(label, 0) + 1
        yield route, label


def run(a):
    t0 = perf_counter()
    log = Log(a.folder)
    nets = [Network(a.net, False), Network(a.back, True)]
    for j, no, base in seeds(a.source, a.ids):
        rng = np.random.default_rng(no + a.seed)
        incumbent = no
        seen = {tuple(base[0])}
        for step in range(a.rounds):
            scored = 0
            best = (j, incumbent, base)
            for i, ((ids, t, s), key) in enumerate(
                pairs(nets, base, j, rng, a.width, a.depth, seen)
            ):
                if i >= a.attempts:
                    break
                ts = _solve(
                    ids,
                    t,
                    s,
                    start=0.0,
                    end=1827.0,
                    weights=None,
                    maxiter=55,
                    reserve=0.02,
                    trace=False,
                )
                if ts is None:
                    continue
                route = ids, *ts
                val, r = log.score(
                    route,
                    "paired/%d/%d/%d/%d/%d-%d/%d-%d" % (no, incumbent, step, i, *key),
                )
                scored += 1
                if val > best[0] + 1e-8:
                    best = val, r, route
                    print(
                        "gain",
                        round(perf_counter() - t0, 2),
                        no,
                        step,
                        i,
                        r,
                        val,
                        key,
                        flush=True,
                    )
                if scored >= a.budget:
                    break
            j, incumbent, base = best
            print(
                "step",
                round(perf_counter() - t0, 2),
                no,
                step,
                "scored",
                scored,
                "best",
                incumbent,
                j,
                flush=True,
            )
    for net in nets:
        net.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ids", type=int, nargs="+", required=True)
    p.add_argument("--net", default="dense.bin")
    p.add_argument("--back", default="dense_rev.bin")
    p.add_argument("--seed", type=int, default=919)
    p.add_argument("--width", type=int, default=90)
    p.add_argument("--depth", type=int, choices=range(1, 17), default=8)
    p.add_argument("--attempts", type=int, default=175)
    p.add_argument("--budget", type=int, default=100)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--source", default="run/evaluations.csv")
    p.add_argument("--folder", default="run")
    run(p.parse_args())
