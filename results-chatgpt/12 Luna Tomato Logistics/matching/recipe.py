"""Rebuild the reported matches using explicit search schedules."""

from pool import Evolution, compile_so, calibrate
import numpy as np


def initial_first(search):
    # Three independently reinforced populations recover the incumbent
    # after two exact weighted vertex-cover recombinations.
    search.kernel = compile_so("base")
    candidates = []
    for params in [
        (7794706, 18000, 10, 0.49, 0.20, 1200, 2),
        (2915324, 18000, 0, 0.47, 0.26, 650, 10),
        (6033365, 12000, 5, 0.49, 0.33, 650, 4),
    ]:
        v, x, _ = search.bp(*params)
        candidates.append((v, f"{search.tag}#{search.number}", x))
    x = search.merge(candidates[0], candidates[1])
    return search.merge(x, candidates[2])


def first(search):
    """Repeat the decisive block update using the pre-diversification population."""
    from solve import archive

    unique = {}
    for d, x in archive("i"):
        n = int(d["evaluation"])
        if n > 5448:
            break
        v = float(d["score"])
        if v < -33510:
            unique.setdefault(round(v, 3), (v, "archive#" + str(n), x))
    elite = []
    for _, rec in sorted(unique.items()):
        if all(np.sum(rec[2] != prev[2]) > 400 for prev in elite):
            elite.append(rec)
        if len(elite) == 160:
            break
    pop = np.stack([a[2] for a in elite])
    prior = np.where(
        pop.mean(0) > 0, -15 * (pop[:20].mean(0) - 0.5) + 12 * elite[1][2], -1e9
    )
    search.kernel = compile_so("probe")
    v, x, _ = search.bp(
        535435,
        8500,
        7,
        0.75,
        0.16,
        400,
        33,
        prior,
        kernel="probe",
        population="first 5448",
    )
    child = (v, search.tag + "#" + str(search.number), x)
    for donor in elite[1:4]:
        child = search.merge(child, donor)
    return child


def second(search):
    # The first kernel is held separately to preserve its floating point
    # instruction sequence on the machine used for these experiments.
    search.kernel = compile_so("base")
    candidates = []
    orig = search.bp

    def add(*args, **params):
        v, x, _ = orig(*args, **params)
        candidates.append((v, f"{search.tag}#{search.number}", x))

    search.bp = add
    calibrate(search)
    for rounds in (600, 1400, 3000):
        for i, mode in enumerate((5, 4, 0, 1, 3, 2, 13, 9, 10, 11, 12, 8)):
            add(137 + i, rounds, 5, 0.47, 0.28, 800, mode)
    for j in range(10):
        rounds = (2200, 4000, 8000, 1600)[j % 4]
        a, b = ((0.48, 0.28), (0.44, 0.22), (0.47, 0.35), (0.49, 0.2))[j % 4]
        for i, mode in enumerate((0, 1, 8, 9)):
            add(137 + (i + 4 * j) * 23, rounds, 5, a, b, 850, mode)

    search.bp = orig
    search.kernel = compile_so("kernel")
    support = np.maximum.reduce([x for _, _, x in candidates])
    prior = np.where(support, np.float32(0), np.float32(-1e9))
    add(7418698, 12000, 2, 0.44, 0.33, 800, 12, prior, support="first 106")
    add(8817408, 12000, 5, 0.44, 0.20, 800, 2, prior, support="first 106")
    merged = search.merge(candidates[-1], candidates[-2])
    return search.improve(merged, 26987, 5000, 0)


if __name__ == "__main__":
    second(Evolution("ii", "recipe"))
