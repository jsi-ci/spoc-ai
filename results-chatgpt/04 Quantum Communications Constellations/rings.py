"""Exploit near-equatorial sites, then optimize the outer constellation."""

from frontier import *
from resonate import ROT, TAU

mid = np.array(
    [
        19,
        33,
        63,
        99,
        70,
        7,
        60,
        78,
        84,
        66,
        98,
        13,
        91,
        0,
        49,
        95,
        5,
        43,
        68,
        31,
        37,
        77,
        89,
        24,
        54,
        4,
        58,
        8,
        2,
    ],
    np.int32,
)


def ring(a, offset=0.344, n=12):
    i = 0.0
    e = 0.0
    v, b = rates(a, e, i)
    r = round((v + b - ROT) * n / TAU) * TAU / n + ROT
    for _ in range(3):
        a = shift(a, e, i, r - rates(a, e, i)[1])
    s, p, f = {
        8: (4, 2, 1),
        10: (5, 2, 0),
        12: (4, 3, 0),
        15: (5, 3, 0),
        16: (8, 2, 1),
        20: (5, 4, 0),
        24: (8, 3, 0),
        30: (6, 5, 0),
        36: (9, 4, 0),
        48: (8, 6, 3),
    }[n]
    return [min(1.8, max(1.06, a)), e, i, offset % TAU], [s, p, f]


def ring_search(job):
    rank, cap, n = job
    rng = random.Random(9261 + rank)
    log = Log("rings", rank)
    initial = seedmap[cap]
    pick = rng.random
    pop = []

    # Distinct upper shell designs remain in competition throughout each restart.
    def add(x):
        f, z = log.fast(x, mid)
        val = f + 0.013 * math.log(budget(x) / cap)
        if len(pop) > 20 and val >= pop[-1][0]:
            return
        sig = tuple(z[18 - 5 : 16]) + tuple(round(z[j] * v) for j, v in [(5, 30), (7, 20), (0, 20)])
        for ix, (_, _, pat) in enumerate(pop):
            if sig == pat:
                if val < pop[ix][0]:
                    pop[ix] = (val, z, sig)
                    pop.sort()
                return
        pop.append((val, z, sig))
        pop.sort()
        if len(pop) > 35:
            pop.pop()

    def newring(y):
        r = pick()
        n = 12 if r < 0.6 else rng.choice([8, 10, 12] if cap <= 32 else [12, 16, 24, 36])
        off = rng.gauss(0.344, 0.027) if n % 12 == 0 else rng.uniform(0, TAU / n)
        a = rng.uniform(1.065, 1.255) if n % 12 == 0 else rng.uniform(1.16, 1.62)
        y[:4], y[10:13] = ring(a, off, n)

    for x in initial[:35]:
        y = x[:]
        add(price(y, cap))
        newring(y)
        add(price(y, cap))
    for j in range(n):
        k = min(len(pop), int(33 * (1 - j / n) ** 0.7) + 2)
        y = pop[int(pick() ** 2 * k)][1][:]
        r = pick()
        if r < 0.13:
            newring(y)
        elif r < 0.26:
            h = rng.choice(initial) if pick() < 0.5 else rng.choice(pop)[1]
            y[5:9], y[13:16] = h[5:9], h[13:16]
            if pick() < 0.7:
                mut(y, 1, rng)
        elif r < 0.43:
            s = rng.randint(4, 10)
            p = max(2, min(10, round((cap - y[10] * y[11]) / s)))
            if pick() < 0.25:
                p = rng.randint(2, p)
            y[13:16] = [s, p, rng.randrange(p)]
            if pick() < 0.66:
                i = rng.uniform(0.36, 0.72)
                y[5:9] = [
                    rng.uniform(2, 2.7),
                    rng.uniform(0, 0.1),
                    i if pick() < 0.5 else math.pi - i,
                    pick() * TAU,
                ]
        elif r < 0.83:
            mut(y, 1, rng, 10 ** rng.uniform(-1.7, 0.8))
        elif r < 0.94:
            mut(y, 0, rng, 10 ** rng.uniform(-1.6, 0.0))
        else:
            y[3] = (y[3] + rng.gauss(0, 0.016)) % TAU
        ratio = rng.uniform(0.72, 1.45) if pick() < 0.22 else 1.0
        price(y, cap, ratio)
        add(y)
    log.close()
    print(rank, cap, pop[0][:2], flush=True)


if __name__ == "__main__":
    data = load(["survey", "evolve", "resonance"])
    caps = [20, 24, 30, 36, 44, 52, 62, 78, 16, 28, 34, 40, 47, 56, 68, 94]
    seedmap = {cap: pool_for(data, cap, 70, "upper") for cap in caps}
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(ring_search, [(i, c, int(sys.argv[1])) for i, c in enumerate(caps)], chunksize=1)
