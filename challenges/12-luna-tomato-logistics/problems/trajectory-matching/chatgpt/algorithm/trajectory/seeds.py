"""Generate low-energy solar-assisted coast arcs by reverse propagation from the Moon."""

import time
from math import acos, atan2, cos, sin, sqrt

import heyoka as hy
import numpy as np

from trajectory.load import udp_module as u

mu = u.CR3BP_MU_EARTH_MOON
A = 1 - mu
par = [mu, u.BCP_MU_S, u.BCP_RHO_S, u.BCP_OMEGA_S]
day = u.T / 86400


def pv(w, O, i, r, v, b):
    s, c = sin(w), cos(w)
    z, h = sin(i), cos(i)
    p, q = sin(O), cos(O)
    x, y = r * (q * c - p * s * h), r * (p * c + q * s * h)
    return [
        x + b,
        y,
        r * s * z,
        v * (-q * s - p * c * h) + y,
        v * (-p * s + q * c * h) - x,
        v * c * z,
    ]


def seedset(n, seed):
    broad = seed == 23
    rlo, rhi, elo, ehi = (
        (0.003, 0.22, -1.6, 0.1) if broad else (0.004, 0.18, -0.83, 0.03)
    )
    rng = np.random.default_rng(seed)
    start = time.time()
    dyn = u.bcp_dyn()
    x, y, z, vx, vy, vz = [k for k, _ in dyn]
    deriv = (x + mu) * vx + y * vy + z * vz
    buff = []

    # Continue through near-Earth pericentres to sample resonances.
    def peri(ta, t, sgn):
        X, Y, Z, V, W, U = ta.update_d_output(t)
        X += mu
        r = sqrt(X * X + Y * Y + Z * Z)
        if r < rhi and r > rlo:
            V -= Y
            W += X
            v = sqrt(V * V + W * W + U * U)
            en = v * v / 2 - A / r
            if en > ehi or en < elo:
                return
            H = (Y * U - Z * W, Z * V - X * U, X * W - Y * V)
            i = acos(max(-1, min(1, H[2] / (r * v))))
            if i > 1.92:
                return
            O = atan2(H[0], -H[1])
            w = atan2(Z / sin(i), X * cos(O) + Y * sin(O))
            buff.append([w, O, i, r, en, wm, Om, im, rm, em, t, tf - t, k])

    ev = hy.nt_event(deriv, callback=peri, direction=hy.event_direction.positive)
    ta = hy.taylor_adaptive(dyn, tol=2.0e-13, nt_events=[ev])
    ta.pars[:] = par
    print("setup", time.time() - start, flush=True)
    for k in range(n):
        wm, Om, tf = rng.random(3) * [6.283185307, 6.283185307, 6.791]
        im = rng.uniform(0.0, 1.57) if k % 2 == 0 else rng.uniform(0.32, 0.82)
        rm = rng.choice([0.00486, 0.00798])
        em = rng.uniform(-0.090, 0.0) if broad else rng.uniform(-0.112, -0.050)
        ta.state[:] = pv(wm, Om, im, rm, sqrt(2 * (mu / rm + em)), A)
        ta.time = tf
        ta.propagate_for(-40.0 if broad else -35.0, max_steps=1400 if broad else 850)
        if k in (1000, 10000) or k % 50000 == 49999:
            print(k, len(buff), time.time() - start, flush=True)

    return np.array(buff)


if __name__ == "__main__":
    import sys

    n, s = map(int, sys.argv[1:])
    a = seedset(n, s)
    np.save("seed%d.npy" % s, a)
    print(s, len(a), a[:4])
