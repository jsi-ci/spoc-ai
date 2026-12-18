"""Outer-shell seed generation only. Run from the optimizer directory.

Compile geom_high.cpp before running. The output is a heuristic geometric
coverage statistic and seven W2 parameters. No complete decision vector is
evaluated here. Combine these seeds with W1 and quality factors in the search.
"""

import numpy as np
from sgp4.api import Satrec, WGS72
from udp import udp

jds = udp.jds[1:]
R = udp.R_p
s = udp.pos_m[:, 1:, :] / R
r = np.linalg.norm(s, axis=2)
th = udp.w_p * 86400 * (jds - udp.jds[0])
lat, lon = udp.rovers_db.T


def angle(l, m):
    return np.stack((np.cos(l) * np.cos(m), np.cos(l) * np.sin(m), np.sin(l + 0 * m)), axis=-1)


rv = angle(lat[:, None], lon[:, None] + th[None, :])
dot = np.einsum("rti,mti->rmt", rv, s)
angle0 = np.arccos(dot / r)
cosz = (dot - 1) / np.sqrt(r**2 - 2 * dot + 1)
t = 525960
twopi = 2 * np.pi


def freq(x, e=0):
    a, i = x
    q = Satrec()
    q.sgp4init(
        WGS72,
        "i",
        1,
        28263,
        0.0,
        0.0,
        0.0,
        e,
        0.0,
        i,
        0.0,
        np.sqrt(398600.4418 / (R * a) ** 3) * 60,
        0.0,
    )
    return np.array([q.nodedot, q.mdot + q.argpdot]) * t / twopi


from sgp4.api import SatrecArray
import random, ctypes as ct

ids = [19, 33, 63, 99]
M = s.copy(order="C")
V = rv[ids].copy(order="C")
delta = angle0[ids]
coeff = (
    (delta > np.arccos(1.05 / r) + np.arccos(1.05 / 1.17) - 0.02)
    | (delta < np.arccos(1.05 / r) - np.arccos(1.05 / 1.17) + 0.02)
).astype(float)
coeff[cosz[ids] >= 0.5] = 0
coeff[(coeff == 0) & (cosz[ids] < 0.5)] = 0.05
d = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
fun = ct.CDLL("./geom_high.so").cover
fun.argtypes = [ct.c_int, d, d, d, d]
fun.restype = ct.c_double
zeros = np.zeros(10)


def evaluate(y):
    a, e, i, w, S, P, F = y
    n = np.sqrt(398600.4418 / (R * a) ** 3) * 60
    sats = []
    for p in range(P):
        for j in range(S):
            q = Satrec()
            q.sgp4init(
                WGS72,
                "i",
                1,
                28263,
                0.0,
                0.0,
                0.0,
                e,
                w,
                i,
                twopi / S * (F * p / P + j),
                n,
                twopi / P * p,
            )
            sats.append(q)
    err, pos, v = SatrecArray(sats).sgp4(jds, zeros)
    if err.any():
        return 0
    return fun(S * P, pos / R, M, V, coeff)


def mu(y):
    a, e, i, w, S, P, F = y
    return freq([a, i], e)[1]


def randomy(low, high):
    while True:
        S = random.randint(4, 10)
        P = random.randint(2, 10)
        if low <= S * P <= high:
            break
    F = random.randrange(P)
    e = random.random() * 0.1
    a = random.uniform(2.1, 2.95)
    i = random.uniform(0.33, 0.85)
    if random.random() < 0.5:
        i = np.pi - i
    w = random.uniform(0, twopi)
    return (a, e, i, w, S, P, F)


def mutate(y, z=None):
    a, e, i, w, S, P, F = y
    if z is None:
        z = 10 ** random.uniform(-1.9, 0.45)
    f = mu(y)
    if random.random() < 0.6:
        i += random.gauss(0, 0.055 * z)
    if random.random() < 0.55:
        e = min(0.1, max(0.0, e + random.gauss(0, 0.045 * z)))
    if random.random() < 0.6:
        w = (w + random.gauss(0, 0.25 * z)) % twopi
    if random.random() < 0.65:
        f += random.gauss(0, 0.012 * z)
    if random.random() < 0.1:
        u = a + random.gauss(0, 0.08 * z)
        f += round((freq([u, i], e)[1] - f) * S) / S
    for _ in range(3):
        v = freq([a, i], e)[1]
        a += (v - f) * 2 * a / (3 * v)
    if not 2 < a < 3.5 or not 0 < i < np.pi:
        return y
    return (float(a), float(e), float(i), float(w), S, P, F)


def improve(low, high, k=8000):
    pop = []
    for step in range(k):
        cut = int(50 * (1.0 - step / k) + 3)
        if step < 350 or random.random() < 0.22 * (1.0 - step / k):
            y = randomy(low, high)
            ix = None
        else:
            ix = int(random.random() ** 2 * len(pop))
            y = mutate(pop[ix][1])
        score = evaluate(y)
        v = (score, y)
        if ix is not None and random.random() < 0.90:
            if v > pop[ix]:
                pop[ix] = v
        else:
            pop.append(v)
        pop.sort(reverse=True)
        pop = pop[:cut]
    return pop[0]


if __name__ == "__main__":
    random.seed(91702)
    for y in [
        (2.4246571058498088, 0.1, 2.485937481373145, 3.5319196517497446, 10, 5, 2),
        (2.2361169623475488, 0.06828223050763185, 0.47010548891133774, 0.756002083547679, 7, 4, 1),
        (2.4444440339383724, 0.0, 0.519105020676692, 0.5464889573688858, 6, 3, 0),
    ]:
        print("current geom", evaluate(y), y, flush=True)
    for j in range(3):
        for low, high in [(16, 21), (24, 30), (36, 40), (45, 50), (56, 65), (70, 80), (10, 15)]:
            print(low, high, improve(low, high, k=4200), flush=True)
