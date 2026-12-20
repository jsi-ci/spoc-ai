"""Turn search results into a fine budget grid, then select the best subset."""

from evolve import *
from subset import score, select


def load(stages):
    blocks = []
    for stage in stages:
        cache = root / (stage + ".npy")
        if not cache.exists():
            ar = np.vstack(
                [
                    np.loadtxt(p, delimiter=",", skiprows=1, usecols=range(5, 30), ndmin=2)
                    for p in sorted(root.glob(stage + "-*.csv"))
                ]
            )
            ar = ar[(ar[:, 2] <= 0) & (ar[:, 3] <= 0) & (ar[:, 0] < 1.2)]
            np.save(cache, ar)
        blocks.append(np.load(cache))
    return np.vstack(blocks)


def vec(row):
    return [*row[5:15].tolist(), *row[15:].astype(int).tolist()]


def pool_for(data, cap, k=10, distinct="orbit", weight=0.016):
    logdiff = np.log(data[:, 1] * 100 / cap)
    potential = data[:, 0] + 0.065 * np.maximum(logdiff, 0) + weight * np.minimum(logdiff, 0)
    order = np.argpartition(potential, min(len(data) - 1, 15000))[:15000]
    order = order[np.argsort(potential[order])]
    hits = set()
    results = []
    for ix in order:
        v = data[ix]
        if distinct == "orbit":
            sig = tuple(np.round(v[[5, 7, 10, 12]], 2)) + tuple(v[15:21])
        elif distinct == "family":
            sig = tuple(v[15:21])
        elif distinct == "fine":
            sig = tuple(np.round(v[[5, 6, 7, 8, 10, 11, 12, 13]], 5)) + tuple(v[15:21])
        elif distinct == "upper":
            sig = tuple(np.round(v[[10, 12]], 2)) + tuple(v[18:21])
        else:
            sig = tuple(v[5:21])
        if sig in hits:
            continue
        hits.add(sig)
        results.append(vec(v))
        if len(results) == k:
            break
    return results


def refine(job):
    rank, group, stage = job
    log = Log(stage, rank)
    for x, grid in group:
        pos = positions_for(x)
        n, m, _ = pos
        ratios = [x[4] / x[9], 1.0, 0.6, 1.5, 2.0, 0.8, 1.2]
        seen = set()
        for c in grid:
            for r in ratios:
                y = price(x[:], float(c), r)
                key = round(y[4], 6), round(y[9], 6)
                if key in seen:
                    continue
                seen.add(key)
                log.fast(y, pos=pos)
    log.close()


def fill(stages, outstage, size=5):
    data = load(stages)
    grid = np.unique(
        np.r_[
            np.linspace(0.44, 5, 16),
            np.linspace(5, 20, 45),
            np.linspace(20, 46, 53),
            np.arange(46, 140),
        ]
    )
    mapping = {}
    for c in grid:
        for x in pool_for(data, c, size, "orbit", 0.020 if c < 50 else 0.012):
            key = tuple(x[:16])
            if key not in mapping:
                mapping[key] = (x, [])
            mapping[key][1].append(c)
    keys = list(mapping.values())
    print("Seed geometries", len(keys), flush=True)
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(refine, [(i, keys[i::8], outstage) for i in range(8)])
    a = load(stages + [outstage])
    ids = select(a[:, :2])
    print("Estimated hypervolume score", score(a[ids, :2]), "best J1", a[ids[-1], 0], flush=True)


if __name__ == "__main__":
    fill(sys.argv[2:], sys.argv[1])
