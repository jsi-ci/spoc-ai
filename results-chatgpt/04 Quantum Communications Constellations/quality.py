"""Per-geometry low-budget extension using active shortest-path sensitivities."""

from polish import *

stages = [
    "survey",
    "evolve",
    "resonance",
    "fill",
    "rings",
    "fill2",
    "polish",
    "fill3",
    "dense",
    "fill4",
    "target",
    "local",
]


def sweep(job):
    rank, group = job
    log = Log("quality", rank)
    for x, levels in group:
        pos = positions_for(x)
        n, m, _ = pos
        valid = np.array(x[16:], np.int32)
        r = x[4] / x[9]
        seen = {}

        # Measure the counts of uses of eta1 and eta2 for the current paths.
        def val(y):
            key = y[4], y[9]
            if key not in seen:
                seen[key] = log.fast(y, mid, pos)[0]
            return seen[key]

        for c in sorted(levels, reverse=True):
            if c >= n + m:
                val(price(x[:], c))
                continue
            best = (1.0e9, 1.0)
            for rr in (r, 1.0, x[4] / x[9]):
                y = price(x[:], c, rr)
                best = min(best, (val(y), rr))
            r = best[1]
            for _ in range(2):
                y = price(x[:], c, r)
                f = val(y)
                k = []
                for index in (4, 9):
                    trial = y[:]
                    if y[index] < 1.001:
                        k.append(0)
                        continue
                    trial[index] *= math.exp(-0.0008)
                    k.append(round((val(trial) - f) * 34 * 280 / 0.0008))
                if min(k) <= 0:
                    break
                rnew = k[0] * m / (k[1] * n)
                trial = price(x[:], c, rnew)
                if val(trial) >= f:
                    break
                r = rnew
    log.close()


if __name__ == "__main__":
    data = load(stages)
    # Reuse nearby elite orbit designs. Each key is a full pair of orbits.
    groups = {}
    grid = np.unique(
        np.r_[
            np.geomspace(0.04, 1, 45),
            np.linspace(1, 21, 241),
            np.linspace(21, 46, 101),
            np.arange(46, 125, 1),
        ]
    )
    for c in np.unique(np.r_[np.arange(1, 26), np.arange(26, 48, 2), np.arange(48, 126, 4)]):
        area = grid[np.abs(grid - c) <= (1.01 if c < 26 else 1.5 if c < 48 else 2.01)]
        for y in pool_for(data, c, 4, "orbit", 0.020 if c < 40 else 0.009):
            key = tuple(y[:16])
            if key not in groups:
                groups[key] = (y, set())
            groups[key][1].update(map(float, area))
    jobs = list(groups.values())
    print("quality", len(jobs), sum(len(b) for _, b in jobs), flush=True)
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(sweep, [(i, jobs[i::8]) for i in range(8)])
    a = load(stages + ["quality"])
    ids = select(a[:, :2])
    print("Provisional", score(a[ids, :2]), "best J1", a[ids[-1], 0], flush=True)
