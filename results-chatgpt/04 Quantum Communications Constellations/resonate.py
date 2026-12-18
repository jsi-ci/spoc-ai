"""Generate orbits that repeat with the planet's rotation on the sampled epochs."""

from evolve import *

TAU = math.tau
ROT = udp.w_p * T * 60 % TAU


def repeat(rng, mode, cap):
    while True:
        S = rng.randint(4, 10)
        P = rng.randint(2, 10)
        if cap <= 32:
            S = rng.randint(4, 6)
            P = rng.randint(2, 3)
        if mode == "polar":
            P = rng.choice([4, 5, 6, 7, 8, 9, 9, 9, 10])
            S = rng.choice([4, 4, 5, 6, 7, 8])
        if S * P < cap * 0.69 or (mode == "polar" and S * P <= cap - 10):
            break
    F = rng.randrange(P)
    e = 0.0
    if mode == "equator":
        sigma = rng.choice([-1, 1])
        i = 0 if sigma == 1 else math.pi - 1.0e-5
        a = rng.uniform(1.061, 1.52)
        while math.gcd(S + sigma * F, P) != 1:
            F = rng.randrange(P)
        w = rng.random() * TAU
        v, b = rates(a, e, i)
        r = round((v + sigma * (b - ROT)) * S * P / TAU) * TAU / (S * P)
        for _ in range(3):
            a = shift(a, e, i, r - sigma * (rates(a, e, i)[1] - ROT))
    else:
        a = rng.uniform(1.061, 1.54)
        i = rng.uniform(0.09, 0.85) if mode == "low" else rng.uniform(1.10, 1.55)
        if rng.random() < 0.5:
            i = math.pi - i
        if mode == "polar" or rng.random() < 0.25:
            F = 0
        v, b = rates(a, e, i)
        node = round((b - ROT) * P / TAU)
        target = ROT + node * TAU / P
        # The target rate is proportional to cos(i) to first order in J2.
        if abs(target) > abs(rates(a, e, 0.0)[1]) * 0.99999:
            return repeat(rng, mode, cap)
        phi = TAU * (round(v * S / TAU - node * F / P) + node * F / P) / S
        for _ in range(5):
            i = (
                math.acos(min(1.0, max(-1.0, target * math.cos(i) / rates(a, e, i)[1])))
                if abs(math.cos(i)) > 1.0e-9
                else math.acos(target / rates(a, e, 0.0)[1])
            )
            a = shift(a, e, i, phi)
        if mode == "polar":
            w = math.pi / 2 + math.atan(math.cos(i) * math.tan(math.pi / 18)) + rng.gauss(0, 0.065)
        else:
            w = rng.random() * TAU
    return [min(1.8, max(1.06, a)), e, i, w], [S, P, F]


def directed(rng, cap):
    u, v = family(rng, 1)
    u[0] = rng.uniform(2.01, 2.95)
    u[2] = rng.uniform(0.30, 0.73)
    if rng.random() < 0.5:
        u[2] = math.pi - u[2]
    for _ in range(20):
        if 0.25 * cap < v[0] * v[1] < 0.85 * cap:
            break
        v = family(rng, 1)[1]
    return u, v


def trial(job):
    rank, cap, n, mode = job
    rng = random.Random(1377 + rank)
    log = Log("resonance", rank)
    initial = sorted(
        seeds,
        key=lambda z: (
            z[0]
            + 0.064 * max(0.0, math.log(budget(z[1]) / cap))
            + 0.014 * min(0.0, math.log(budget(z[1]) / cap))
        ),
    )[:500]
    pop = []
    for j in range(n):
        if j < 100 or rng.random() < 0.42 * (1 - j / n):
            y = rng.choice(initial)[1][:]
            y[:4], y[10:13] = repeat(rng, mode, cap)
            if rng.random() < 0.47:
                y[5:9], y[13:16] = directed(rng, cap)
        else:
            y = pop[int(rng.random() ** 2 * len(pop))][1][:]
            t = rng.random()
            if t < 0.14:
                y[:4], y[10:13] = repeat(rng, mode, cap)
            elif t < 0.32:
                if rng.random() < 0.5:
                    y[5:9], y[13:16] = directed(rng, cap)
                else:
                    b = rng.choice(initial)[1]
                    y[5:9], y[13:16] = b[5:9], b[13:16]
            elif t < 0.69:
                mut(y, 1, rng)
            elif t < 0.84:
                y[3] = (y[3] + rng.gauss(0, 0.05)) % TAU
            else:
                mut(y, 0, rng, 10 ** rng.uniform(-1.9, -0.35))
        price(y, cap, 1 if rng.random() < 0.8 else rng.uniform(0.72, 1.4))
        f, y = log.fast(y)
        f += 0.012 * math.log(budget(y) / cap)
        if len(pop) < 28 or f < pop[-1][0]:
            pop.append((f, y))
            pop.sort()
            pop = pop[: int(26 * (1 - j / n) + 2)]
    log.close()
    print(rank, mode, cap, pop[0], flush=True)


if __name__ == "__main__":
    start()
    seeds = get_seeds(["survey", "evolve"])
    modes = ["equator", "low", "polar"]
    caps = [64, 92, 42, 128, 26]
    jobs = [
        (i * 3 + j, c, int(sys.argv[1]), m)
        for i, c in enumerate(caps)
        for j, m in enumerate(modes)
        if m != "polar" or c >= 42
    ]
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(trial, jobs, chunksize=1)
