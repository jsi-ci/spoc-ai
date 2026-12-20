"""Check the fast ephemeris/Lambert code against pykep on random transfers."""
import numpy as np, pykep as pk
from astro import EL, SMA, ECC, INC, RAAN, ARGP, M0, MU, eph_batch, dv_pairs

N = 20000; rng = np.random.default_rng(0); T0 = pk.epoch_from_iso_string("30190302T000000")
i, j = rng.integers(0, 10000, N), rng.integers(0, 10000, N); s = rng.uniform(0, 1780, N); tof = rng.uniform(3, 40, N)
A, B, o = np.zeros((6, N)), np.zeros((6, N)), np.zeros(N)
eph_batch(EL, i, s, A, N); eph_batch(EL, j, s + tof, B, N); dv_pairs(A, B, tof, o, N)
P = lambda q: pk.planet.keplerian(T0, (SMA[q], ECC[q], INC[q], RAAN[q], ARGP[q], M0[q]), MU, 1, 1, 1.1)
err, n = 0.0, 0
for k in range(N):
    r1, v1 = P(i[k]).eph(T0.mjd2000 + s[k]); r2, v2 = P(j[k]).eph(T0.mjd2000 + s[k] + tof[k])
    ang = np.degrees((np.arctan2(r2[1], r2[0]) - np.arctan2(r1[1], r1[0])) % (2 * np.pi))
    if ang > 150: continue                                   # arcs > 180 deg are deliberately rejected by astro._dv
    l = pk.lambert_problem(r1=r1, r2=r2, tof=tof[k] * 86400, mu=MU, cw=False, max_revs=0)
    d = np.linalg.norm(np.array(v1) - l.get_v1()[0]) + np.linalg.norm(np.array(v2) - l.get_v2()[0])
    if d < 10000: err = max(err, abs(d - o[k])); n += 1      # one full tank is 10 km/s
print(f"fast model vs pykep: {n} usable transfers, max DV error {err:.2e} m/s")
assert n > 50 and err < 1e-3
