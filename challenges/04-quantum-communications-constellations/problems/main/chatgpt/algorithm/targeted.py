"""Outer-plane search against a small pool of high-value inner rings."""

from polish import *


def grow(job):
    rank, B, n = job
    rng = random.Random(193020 + rank)
    log = Log("target", rank)
    base = groups[B]
    pop = []

    def test(y):
        r = rng.choice([0.83, 0.93, 1.0, 1.0, 1.0, 1.0, 1.0, 1.09, 1.22]) if B < 25 else 1.0
        price(y, B, r)
        f, z = log.fast(y, mid)
        return f + 0.007 * math.log(budget(z) / B), z

    options = [
        (s, p)
        for s in range(4, 11)
        for p in range(2, 11)
        if 0.77 * B <= s * p + base[0][10] * base[0][11] <= 1.1 * B
    ]
    if not options:
        options = [(5, 2), (4, 2), (6, 2)]

    def sample():
        y = rng.choice(base)[:]
        u = rng.choice(good)
        if rng.random() < 0.45:
            i = rng.uniform(0.39, 0.65)
            y[5:9] = [
                rng.uniform(2.10, 2.52),
                rng.uniform(0.0, 0.1),
                i if rng.random() < 0.55 else math.pi - i,
                rng.random() * TAU,
            ]
        else:
            y[5:9] = u[5:9]
            nudge(y, 1, rng, 10 ** rng.uniform(-1.7, 0.7))
        y[13:15] = rng.choice(options)
        y[15] = rng.randrange(y[14])
        return y

    for z in base:
        pop.append(test(z[:]))
    for j in range(n):
        k = max(4, int(55 * (1.0 - j / n) ** 1.4))
        choose = rng.random()
        if j < 130 or choose < 0.20 * (1 - j / n):
            v = test(sample())
            pop.append(v)
        else:
            idx = int(rng.random() ** 1.65 * len(pop))
            x = pop[idx][1][:]
            if rng.random() < 0.15:
                z = rng.choice(base)
                x[:4], x[10:13] = z[:4], z[10:13]
            elif rng.random() < 0.13:
                x[13:15] = rng.choice(options)
                x[15] = rng.randrange(x[14])
            else:
                h = int(rng.random() < 0.82)
                scale = 10 ** rng.uniform(-1.75, 0.6)
                if rng.random() < 0.28:
                    mut(x, h, rng, scale)
                else:
                    nudge(x, h, rng, scale)
            val = test(x)
            if rng.random() < 0.945:
                pop[idx] = min(val, pop[idx])
            else:
                pop.append(val)
        pop.sort()
        pop = pop[:k]
    v, x = pop[0]
    f, z = improve(log, x, 900, rng, mid, 0.00028)
    print(rank, B, budget(z), f, z, flush=True)
    log.close()


if __name__ == "__main__":
    data = load(["rings", "polish", "dense", "resonance"])
    caps = [
        12,
        18,
        20,
        22,
        24,
        26,
        28,
        30,
        32,
        34,
        36,
        39,
        42,
        44,
        47,
        51,
        54,
        57,
        60,
        63,
        68,
        72,
        76,
        80,
    ]
    groups = {B: pool_for(data, B, 24, "orbit", 0.020) for B in caps}
    good = sum(groups.values(), [])
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(grow, [(i, c, int(sys.argv[1])) for i, c in enumerate(caps)], chunksize=1)
