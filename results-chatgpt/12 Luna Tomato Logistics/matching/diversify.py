"""Explore alternatives by discouraging repeated deviations from the elite population."""

import random
import sys
import numpy as np
from pool import Evolution, compile_so
from solve import archive


def optimize(tag, seed, trials, variant):
    rng = random.Random(seed)
    choose = rng.choice
    r = Evolution("i", tag)
    unique = {}
    for d, x in archive("i"):
        if int(d["evaluation"]) > 5448:
            break
        v = float(d["score"])
        if v < -33510:
            unique.setdefault(round(v, 3), (v, "archive#" + d["evaluation"], x))
    elite = []
    for _, rec in sorted(unique.items()):
        if all(np.sum(rec[2] != prev[2]) > 400 for prev in elite):
            elite.append(rec)
        if len(elite) == 160:
            break
    pop = np.stack([a[2] for a in elite])
    average = pop.mean(0)
    conf = pop[:20].mean(0)
    support = average > 0
    # Discount recently overused choices. An adaptive field with finite
    # memory allows the trajectory to return to a formerly occupied region.
    debt = np.zeros_like(average)
    anchor = None
    kernel = ["base", "thermal", "probe"][variant % 3]
    r.kernel = compile_so(kernel)
    for it in range(trials):
        noise = choose((0, 2, 4, 7))
        mode = choose([2, 10, 3, 11, 12])
        if kernel == "thermal":
            mode += 256 * choose((35, 60, 120, 160)) + choose([0, 16])
        if kernel == "probe":
            mode = choose([0, 2, 4, 5, 8, 32, 33, 34, 36, 64])
        decay = choose([0.80, 0.92, 0.97])
        penalty = choose([6, 10, 18, 24, 32])
        pull = choose([-15, 0, 10, 20, 30])
        shift = choose([0, 0, 0, 8, 12])
        if it % 15 == 0:
            anchor = choose(elite[:6])
            debt[:] = 0
        prior = (
            pull * (conf - 0.5) - np.clip(penalty * debt, -42, 42) + shift * anchor[2]
        )
        if variant % 2:
            prior += (choose([0, 10, 25, 40])) * (conf - average)
        prior = np.where(support, prior, -1e9)
        rounds = choose([3000, 5500, 8500, 11500])
        damp = (
            choose([0.455, 0.48, 0.49])
            if kernel != "probe"
            else choose([0.62, 0.75, 0.81])
        )
        gain = choose([0.1, 0.16, 0.2, 0.26])
        seed0 = rng.randrange(10000000)
        v, x, h = r.bp(
            seed0,
            rounds,
            noise,
            damp,
            gain,
            choose([400, 500, 700]),
            mode,
            prior,
            driver="diversify",
            variant=variant,
            initial_seed=seed,
            iteration=it,
            decay=decay,
            penalty=penalty,
            pull=pull,
            shift=shift,
            parent=anchor[1],
            kernel=kernel,
        )
        debt = decay * debt + (x - average)
        if v < -33558.5:
            child = (v, tag + "#" + str(r.number), x)
            for parent in elite[1:4]:
                child = r.merge(child, parent)
            child = r.improve(child, seed0, 4500, 0)
            if child[0] < -33563.5:
                r.merge(child, elite[0])
        if r.high < -33567.5641:
            break
    r.file.close()


if __name__ == "__main__":
    optimize(sys.argv[1], *map(int, sys.argv[2:]))
