"""Focus hard-to-improve cost levels using swaps and proximity search."""

from polish import *


def local(job):
    rank, c, n = job
    log = Log("local", rank)
    rng = random.Random(99593 + rank)

    def quality(y):
        if c < 20:
            price(y, c, rng.uniform(0.78, 1.08))
        else:
            price(y, c)
        return y

    def mark(y):
        f, z = log.fast(quality(y), mid)
        return f + 0.004 * math.log(budget(z) / c), z

    vals = []
    pool = sets[c]
    for x in pool:
        vals.append(mark(x[:]))
    for k in range(250):
        z = rng.choice(pool)[:]
        other = rng.choice(small if c < 41 else large)
        z[5:9], z[13:16] = other[5:9], other[13:16]
        if rng.random() < 0.54 and c > 55:
            z[:4], z[10:13] = rng.choice(large)[:4], [4, rng.choice([3, 6, 9]), 0]
            if z[2] > 0.1:
                continue
            if z[11] == 9:
                z[12] = rng.choice([0, 2, 5, 8])
        if rng.random() < 0.5:
            if c < 25:
                z[13:16] = [max(4, min(9, round((c - 8) / 2))), 2, rng.randrange(2)]
            else:
                p = max(2, min(10, round((c - z[10] * z[11]) / z[13])))
                z[14] = p
                z[15] = rng.randrange(p)
        if z[10] * z[11] + z[13] * z[14] <= max(26, c * 1.14):
            vals.append(mark(z))
    vals.sort()
    seen = set()
    keep = []
    for f, x in vals:
        sig = (round(x[0], 3), round(x[5], 3), *x[10:16])
        if sig in seen:
            continue
        seen.add(sig)
        keep.append((f, x))
        if len(keep) == 7:
            break
    for m, ct, heat in [(3, n // 7, 0.00045), (2, n // 3, 0.00022), (1, n // 2, 0.00008)]:
        results = []
        for f, x in keep:
            v, z = improve(log, x, ct, rng, mid, heat)
            results.append((v + 0.004 * math.log(budget(z) / c), z))
        keep = sorted(results)[:m]
    log.close()
    print(rank, c, keep[0], flush=True)


if __name__ == "__main__":
    data = load(["rings", "polish", "dense", "target"])
    caps = [6, 14, 20, 22, 25, 30, 36, 42, 50, 57, 62, 70, 80, 92, 104, 116, 124, 136]
    sets = {c: pool_for(data, c, 32, "orbit", 0.012) for c in caps}
    small = sum([sets[c][:14] for c in caps if c < 41], [])
    large = sum([sets[c][:14] for c in caps if c > 41], [])
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(local, [(i, c, int(sys.argv[1])) for i, c in enumerate(caps)], chunksize=1)
