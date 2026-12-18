"""Steady-state search targeting multiple infrastructure budgets (units of 1000)."""

from engine import *
import math, random, multiprocessing as mp
from sgp4.api import Satrec, WGS72
from survey import family

T = 365.25 * 1440


def rates(a, e, i):
    q = Satrec()
    q.sgp4init(
        WGS72,
        "i",
        1,
        udp._t0 - udp.ep_ref.mjd2000,
        0.0,
        0.0,
        0.0,
        e,
        0.0,
        i,
        0.0,
        math.sqrt(udpmod.MU_EARTH / a**3 / udpmod.EARTH_RADIUS**3) * 60,
        0.0,
    )
    return (q.mdot + q.argpdot) * T, q.nodedot * T


import pykep as udpmod


def shift(a, e, i, angle):
    # Recover the semi-major axis giving a specified annual argument drift.
    for _ in range(3):
        v = rates(a, e, i)[0]
        a += (v - angle) * (2 * a / (3 * v))
    return a


def mut(y, h, rng, scale=None):
    k = h * 5
    j = 10 + 3 * h
    a, e, i, w = y[k : k + 4]
    S, P, F = y[j : j + 3]
    amin, amax, emax = (2, 3.5, 0.1) if h else (1.06, 1.8, 0.02)
    pick = rng.random
    if scale is None and pick() < 0.16:
        n = rng.randrange(3)
        if n == 0:
            S = min(10, max(4, S + rng.choice([-2, -1, 1, 2])))
        if n == 1:
            P = min(10, max(2, P + rng.choice([-2, -1, 1, 2])))
        if n == 2 or pick() < 0.35:
            F = rng.randrange(P)
        y[j : j + 3] = [S, P, F]
    elif scale is None and pick() < 0.16:
        u, v = family(rng, h)
        y[k : k + 4] = u
        if pick() < 0.4:
            y[j : j + 3] = v
    else:
        if scale is None:
            scale = 10 ** rng.uniform(-1.9, 0.45)
        which = rng.randrange(7)
        target = rates(a, e, i)[0]
        if which in [1, 4, 5, 6]:
            i = min(math.pi, max(0.0, i + rng.gauss(0, 0.045 * scale)))
        if which in [2, 5, 6]:
            e = min(emax, max(0.0, e + rng.gauss(0, emax * 0.3 * scale)))
        if which in [0, 4, 5, 6]:
            w = (w + rng.gauss(0, 1.2 * scale / S)) % math.tau
        if which in [3, 4, 5, 6]:
            target += rng.gauss(0, 0.30 * scale / S)
        if which == 6 and pick() < 0.5:
            aa = min(amax, max(amin, a + rng.gauss(0, 0.07 * scale)))
            target += round((rates(aa, e, i)[0] - target) * S / math.tau) * math.tau / S
        a = min(amax, max(amin, shift(a, e, i, target)))
        y[k : k + 4] = [a, e, i, w]
    return y


def price(x, cap, r=1.0):
    n = x[10] * x[11]
    m = x[13] * x[14]
    b = min(1.0, cap / (n * r + m))
    a = min(1.0, r * b)
    if a == 1.0:
        b = min(1.0, (cap - n) / m)
    elif b == 1.0:
        a = min(1.0, (cap - m) / n)
    x[4] = max(1.0, 1000.0 * a)
    x[9] = max(1.0, 1000.0 * b)
    return x


def budget(x):
    return (x[4] * (x[10] * x[11]) + x[9] * (x[13] * x[14])) / 1000


def evolve(job):
    rank, cap, n, stage = job
    rng = random.Random(24333 + rank + int(cap * 51))
    pick = rng.random
    log = Log(stage, rank)

    def proxy(t):
        f, x = t
        cost = budget(x)
        return f + 0.066 * max(0.0, math.log(cost / cap)) + 0.012 * min(0.0, math.log(cost / cap))

    initial = sorted(seeds, key=proxy)[:180]
    pop = []

    def assess(y, ids=allids):
        f, y = log.fast(y, ids)
        cost = budget(y)
        fitness = f + 0.011 * min(0.0, math.log(cost / cap))
        return fitness, y

    for _, x in initial[:85]:
        pop.append(assess(price(x[:], cap)))
    pop.sort()
    for t in range(n):
        size = max(8, int(48 * (1 - t / n) ** 1.4))
        idx = int(pick() ** 2 * min(len(pop), size))
        par = pop[idx][1]
        y = par[:]
        h = rng.randrange(2)
        if pick() < 0.20:
            donor = rng.choice(initial if pick() < 0.35 else pop[:size])[1]
            y[5 * h : 5 * h + 4] = donor[5 * h : 5 * h + 4]
            y[10 + h * 3 : 13 + h * 3] = donor[10 + h * 3 : 13 + h * 3]
        else:
            mut(y, h, rng)
            if pick() < 0.15:
                mut(y, 1 - h, rng)
        ratio = (
            (par[4] / par[9]) * math.exp(rng.gauss(0, 0.14))
            if pick() < 0.35
            else (1.0 if pick() < 0.3 else par[4] / par[9])
        )
        price(y, cap, ratio)
        if y[:16] == par[:16]:
            continue
        v = assess(y)
        # Restrict near-duplicates and preserve alternatives in distinct families.
        if v[0] < pop[-1][0]:
            if y[10:16] == par[10:16] and v[1][-4:] == par[-4:] and pick() < 0.8:
                if v[0] < pop[idx][0]:
                    pop[idx] = v
            else:
                pop.append(v)
            pop.sort()
            pop = pop[: size + 2]
    log.close()
    print(rank, cap, pop[0], flush=True)


def get_seeds(stages):
    return [
        (float(s[5]), parse(s))
        for p in stages
        for s in rows(p)
        if float(s[5]) < 1.1 and float(s[8]) <= 0 and float(s[7]) <= 0
    ]


if __name__ == "__main__":
    start()
    seeds = get_seeds(["survey"])
    caps = [16, 23, 31, 42, 58, 77, 102, 134, 10, 19, 27, 36, 49, 65, 88, 118]
    with mp.get_context("fork").Pool(8) as pool:
        pool.map(
            evolve,
            [(rank, c, int(sys.argv[1]), "evolve") for rank, c in enumerate(caps)],
            chunksize=1,
        )
