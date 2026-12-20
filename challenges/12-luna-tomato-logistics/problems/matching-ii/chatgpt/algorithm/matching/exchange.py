"""Explore exchanges from distinct warm starts, then cross the best descendants."""

from solve import archive
from pool import Evolution
import numpy as np
import sys


def optimize(tag, seed, trials):
    r = Evolution("i", tag)
    pool = []
    for d, x in archive("i"):
        if float(d["score"]) < -33553 and int(d["evaluation"]) <= 5448:
            pool.append((float(d["score"]), "archive#" + d["evaluation"], x))
    seeds = []
    for rec in sorted(pool, key=lambda p: p[0]):
        if all(np.sum(rec[2] != prev[2]) > 120 for prev in seeds):
            seeds.append(rec)
        if len(seeds) >= trials:
            break
    print("seeds", len(seeds))
    elite = []
    for i in range(trials):
        rec = seeds[i % len(seeds)]
        other = r.improve(rec, seed + i, 6500, 0)
        if other[0] < -33560:
            other = r.improve(other, seed + i + 1000, 12000, 1 + (i % 2))
        if other[0] < -33556:
            for old in elite[:4]:
                other = r.merge(other, old)
            elite.append(other)
            elite.sort(key=lambda t: t[0])
        if r.high < -33567.5641:
            break
    r.file.close()


if __name__ == "__main__":
    optimize(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
