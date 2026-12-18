"""Grow and recombine densely populated Walker shells, then refine."""

from polish import *


def dense(job):
    rank, cap, n = job
    rng = random.Random(92103 + rank)
    log = Log("dense", rank)
    bank = {}

    def add(y):
        price(y, cap)
        f, z = log.fast(y, mid)
        v = f + 0.005 * math.log(budget(z) / cap)
        sig = (*z[10:16], round(z[0] * 9), round(z[5] * 9), round(z[7] * 10))
        if sig not in bank or bank[sig][0] > v:
            bank[sig] = (v, z)

    for x in candidates[cap]:
        add(x[:])
    for step in range(1250):
        a = rng.choice(low)
        y = a[:]
        u = rng.choice(high)
        y[5:9], y[13:16] = u[:4], u[4:]
        if rng.random() < 0.54:
            if rng.random() < 0.5:
                y[13] = min(10, max(4, round((cap - y[10] * y[11]) / y[14])))
            else:
                y[14] = min(10, max(2, round((cap - y[10] * y[11]) / y[13])))
                y[15] = rng.randrange(y[14])
        if rng.random() < 0.4:
            # Densify W1 by interleaving additional planes.
            y[11] = min(10, y[11] * rng.choice([2, 3]))
            if rng.random() < 0.4:
                y[12] = rng.randrange(y[11])
        if cap * 0.68 <= y[10] * y[11] + y[13] * y[14] <= cap * 1.10:
            add(y)
    elite = sorted(bank.values())[:18]
    for step, ct in enumerate([n // 16, n // 5, n // 2, n]):
        new = []
        for _, x in elite:
            f, z = improve(log, x, ct, rng, mid, [0.0007, 0.00045, 0.00035, 0.00016][step])
            new.append((f + 0.005 * math.log(budget(z) / cap), z))
        elite = sorted(new)[: [8, 4, 2, 1][step]]
        print(rank, step, cap, elite[0], flush=True)
    log.close()


if __name__ == "__main__":
    data = load(["survey", "evolve", "rings", "resonance", "polish"])
    caps = [57, 62, 72, 80, 92, 102, 116, 132, 46, 52, 68, 76, 88, 96, 110, 138]
    high = [
        list(ast.literal_eval(s.split(" ", 2)[2])[1])
        for s in open("geometry/high.log")
        if s[0].isdigit()
    ]
    candidates = {c: pool_for(data, c, 32, "orbit", 0.010) for c in caps}
    low = []
    for c in [46, 52, 62, 72, 92, 110, 132]:
        for x in candidates[c][:15]:
            low.append(x)
            high.append(x[5:9] + x[13:16])
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(dense, [(i, c, int(sys.argv[1])) for i, c in enumerate(caps)], chunksize=1)
