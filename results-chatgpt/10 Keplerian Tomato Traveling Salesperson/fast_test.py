"""Optional randomized checks of individual transfers against the ESA UDP.
Compile with g++ -std=c++17 -O3 -march=native -fno-math-errno -shared -fPIC fast_test.cpp -o fast_test.so
"""

import numpy as np, ctypes as ct, math
import timing  # Inserts the ESA utility directory on the Python import path
from large import udp

lib = ct.CDLL("./fast_test.so")
D = ct.c_double
I = ct.c_int
P = ct.c_void_p
lib.cost.argtypes = [P, P, D, D, I, I]
lib.cost.restype = D
lib.eph.argtypes = [P, D, P]
lib.eph.restype = None
rng = np.random.default_rng(411)
x = udp.tomato_orbital_parameters
N = len(x)
ephx = np.zeros(6)
errs = []
errs2 = []
best = [0.0]
G = [np.where((x[:, 0] > 5e6) == k)[0] for k in (0, 1)]
for k in range(12000):
    t = float(rng.random() * 600)
    if k % 4 == 0:
        i, j = map(int, rng.choice(N, 2, replace=False))
    else:
        g = G[k % 2]
        i = int(rng.choice(g))
        j = int(rng.choice(g[np.abs(x[g, 2] - x[i, 2]) < 0.177]))
        if i == j:
            continue
    period = 2 * math.pi / math.sqrt(4.9048695e12 / x[i, 0] ** 3) / 86400
    tof = 10 ** float(rng.uniform(-2.2, 1)) * period
    if k % 10 == 1:
        tof = 10 ** float(rng.uniform(-4, -2))
    ai = x[i].ctypes.data
    aj = x[j].ctypes.data
    lib.eph(ai, t, ephx.ctypes.data)
    actual = np.ravel(udp.tomatoes[i].eph(t))
    errs2.append(
        np.r_[
            np.linalg.norm(actual[:3] - ephx[:3]), np.linalg.norm(actual[3:] - ephx[3:])
        ]
    )
    c = lib.cost(ai, aj, t, tof, -1, 0)
    d = udp.compute_transfer(i, j, t, tof)
    diff = abs(c - d)
    errs.append([c, d, diff])
    if c < 650 and diff > best[0]:
        best = [diff, i, j, t, tof, c, d]
    if diff > 0.001 and min(c, d) < 5000:
        print("warning", i, j, t, tof, c, d, diff, flush=True)
    if k % 2000 == 0:
        print("interim", k, best, flush=True)
print("ephem errors", np.quantile(errs2, [0.5, 0.9, 0.99, 1], axis=0))
errs = np.asarray(errs)
for cutoff in [100, 600, 3000, 1e99]:
    p = errs[errs[:, 0] < cutoff]
    print(cutoff, len(p), np.quantile(p[:, 2], [0.5, 0.9, 0.999, 1]))
print(best)
