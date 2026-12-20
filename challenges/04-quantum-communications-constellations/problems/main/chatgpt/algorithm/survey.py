"""Stratified exploration of the constellation families."""

from engine import *
import multiprocessing as mp, random, math


def family(rng, h, limit=10):
    S = rng.randint(4, limit)
    P = rng.randint(2, limit)
    F = rng.randrange(P)
    a = rng.uniform(2, 3.5) if h else rng.uniform(1.12, 1.8)
    e = rng.uniform(0, 0.1 if h else 0.02)
    i = rng.uniform(0, math.pi)
    w = rng.uniform(0, math.tau)
    return [a, e, i, w], [S, P, F]


def worker(job):
    rank, n = job
    rng = random.Random(3109 + rank)
    log = Log("survey", rank)
    best = 10
    for j in range(n):
        low, ints1 = family(rng, False)
        high, ints2 = family(rng, True)
        if rank in (0, 1):
            ints1[1] = rng.randint(2, 4)
        if rank in (2, 3):
            ints2[1] = rng.randint(2, 4)
        if rank in (4, 5):
            ints1[:2] = [rng.randint(7, 10), rng.randint(7, 10)]
            ints2[:2] = [rng.randint(7, 10), rng.randint(7, 10)]
        x = low + [1000.0] + high + [1000.0] + ints1 + ints2
        f, y = log.fast(x)
        if f < best:
            best = f
            bx = y
    log.close()
    print(rank, best, bx, flush=True)


if __name__ == "__main__":
    start()
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(worker, [(i, int(sys.argv[1])) for i in range(8)])
