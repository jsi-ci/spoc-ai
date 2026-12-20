"""Refine individual families with multi-start annealing and phase-preserving mutations."""

from rings import *
import ast


def nudge(y, h, rng, scale):
    j = h * 5
    a, e, i, w = y[j : j + 4]
    emin, emax = (0, 0.1 if h else 0.02)
    amin, amax = (2.0, 3.5) if h else (1.06, 1.8)
    q = rng.randrange(12)
    speed, omega = rates(a, e, i)
    tilt = 0.022 if h else (0.01 if min(i, math.pi - i) > 0.1 else 0.018)
    ph = 0.015 if h else 0.007
    if q in (0, 4, 5, 7, 9, 10, 11):
        i = min(math.pi, max(0.0, i + rng.gauss(0, tilt * scale)))
    if q in (1, 5, 6, 7, 9, 10, 11):
        e = min(emax, max(emin, e + rng.gauss(0, emax * 0.22 * scale)))
    dv = rng.gauss(0, ph * scale) if q in (2, 4, 6, 7, 8, 10, 11) else 0
    if q in (3, 7, 8, 9, 11):
        w += rng.gauss(0, ph * 3.2 * scale)
    if q in (8, 10, 11):
        w -= dv * 5
    if rng.random() < 0.14:
        S = y[10 + h * 3]
        dv += rng.randint(-S * 4, S * 4) * TAU / S
    speed += dv
    a = shift(a, e, i, speed)
    if not h and min(i, math.pi - i) < 0.18:
        target = speed + math.copysign(1.0, math.pi / 2 - i) * (omega - rates(a, e, i)[1])
        a = shift(a, e, i, target)
    y[j : j + 4] = [min(amax, max(amin, a)), e, i, w % TAU]
    return y


def improve(log, x, n, rng, ids, temperature=0.00055):
    f, x = log.fast(x, ids)
    top = (f, x)
    for t in range(n):
        frac = 1.0 - t / n
        heat = temperature * frac**2
        y = x[:]
        if rng.random() < 0.15:
            h = rng.randrange(2)
            mut(y, h, rng, 10 ** rng.uniform(-1.6, 0.5) * frac)
        else:
            h = int(rng.random() < 0.63)
            scale = 10 ** rng.uniform(-1.3, 0.54) * (0.12 + frac)
            nudge(y, h, rng, scale)
            if rng.random() < 0.075:
                nudge(y, 1 - h, rng, scale)
        if y[:16] == x[:16]:
            continue
        g, z = log.fast(y, ids)
        if g < f or (heat > 0 and rng.random() < math.exp((f - g) / heat)):
            f, x = g, z
            if f < top[0]:
                top = f, x
        if t == n // 2 or t == int(n * 0.82):
            f, x = top
    return top


def run(job):
    rank, cap, n, stage = job
    rng = random.Random(74193 + rank)
    log = Log(stage, rank)
    base = seedmap[cap]
    pool = {}

    def add(x):
        price(x, cap)
        f, x = log.fast(x, mid)
        rankval = f + 0.010 * math.log(budget(x) / cap)
        sig = (*x[10:16], round(x[5] * 10), round(x[7] * 10))
        if sig not in pool or pool[sig][0] > rankval:
            pool[sig] = (rankval, x)

    for y in base:
        add(y[:])
    for u in high:
        for i in [8, 12, 24]:
            if i + u[4] * u[5] > cap * 1.35:
                continue
            y = base[0][:]
            y[:4], y[10:13] = ring(1.184 if i != 8 else 1.26, 0.352 if i != 8 else 0.264, i)
            y[5:9], y[13:16] = u[:4], u[4:]
            add(y)
    for _ in range(310):
        x = rng.choice(base)[:]
        if rng.random() < 0.75:
            y = rng.choice(others)
            x[5:9], x[13:16] = y[5:9], y[13:16]
        if rng.random() < 0.73:
            s = rng.randint(4, 10)
            p = max(2, min(10, round((cap - x[10] * x[11]) / s)))
            x[13:16] = [s, p, rng.randrange(p)]
        add(x)
    elite = sorted(pool.values())[:12]
    for step, ct in enumerate([n // 8, n // 3, n]):
        new = []
        for _, x in elite:
            f, z = improve(log, x, ct, rng, mid, [0.00072, 0.00045, 0.00028][step])
            new.append((f + 0.010 * math.log(budget(z) / cap), z))
        elite = sorted(new)[: [5, 2, 1][step]]
    log.close()
    print(rank, cap, elite[0], flush=True)


if __name__ == "__main__":
    data = load(["evolve", "rings", "resonance"])
    high = [
        list(ast.literal_eval(s.split(" ", 2)[2])[1])
        for s in open("geometry/high.log")
        if s[0].isdigit()
    ]
    caps = [
        20,
        24,
        30,
        36,
        40,
        52,
        62,
        82,
        16,
        22,
        26,
        32,
        44,
        48,
        57,
        72,
        18,
        28,
        33,
        38,
        47,
        54,
        68,
        92,
    ]
    seedmap = {c: pool_for(data, c, 32, "orbit", 0.020 if c < 40 else 0.013) for c in caps}
    others = sum(seedmap.values(), [])
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(run, [(i, c, int(sys.argv[1]), "polish") for i, c in enumerate(caps)], chunksize=1)
