"""Generate two-impulse transports for a list of orbit pairs from the package root."""

import argparse
import csv
import time
from math import acos, asin, atan2, cos, pi, sin, sqrt

import heyoka as hy
import numpy as np
from scipy.optimize import minimize

from trajectory.load import udp_module as u

mu = u.CR3BP_MU_EARTH_MOON
me = 1 - mu
ta = hy.taylor_adaptive(u.bcp_dyn(), tol=1e-16)
ta.pars[:] = [mu, u.BCP_MU_S, u.BCP_RHO_S, u.BCP_OMEGA_S]


def coast(y, t, dt):
    ta.time = float(t)
    ta.state[:] = y
    ta.propagate_for(float(dt))
    return ta.state.copy()


def orbit(body, idx):
    data, m = (
        (u.udp.earth_data, u.MU_EARTH) if body == "E" else (u.udp.moon_data, u.MU_MOON)
    )
    a, e, i = data[idx]
    rp = a * (1 - e)
    return rp / u.L, sqrt(m * (1 + e) / rp) / u.V, i


def state(center, r, v, i, Omega, theta, tilt=0.0):
    # Barycentric synodic position and velocity at periapsis.
    co, so, ct, st, ci, si = (
        cos(Omega),
        sin(Omega),
        cos(theta),
        sin(theta),
        cos(i),
        sin(i),
    )
    x, y, z = r * (co * ct - so * ci * st), r * (so * ct + co * ci * st), r * si * st
    a, b = v * cos(tilt), v * sin(tilt)
    return np.array(
        [
            center + x,
            y,
            z,
            a * (-co * st - so * ci * ct) + b * so * si + y,
            a * (-so * st + co * ci * ct) - b * co * si - x,
            a * si * ct + b * ci,
        ]
    )


class Transfer:
    def __init__(self, E, L):
        self.E, self.L = int(E), int(L)
        self.r, self.v, self.i = orbit("E", E)
        self.R, self.V, self.I = orbit("L", L)
        self.s = sqrt(2 * me / self.r)
        self.S = sqrt(2 * mu / self.R)

    def seed(self, side=1, branch=1, epoch=0):
        e = 0 if side == 1 else pi
        # The Hohmann apogee has a nodal crossing. Rotate it to coincide with the Moon.
        t = pi * sqrt(((1 + self.r) / 2) ** 3 / me)
        va = sqrt(2 * me * self.r / (1 + self.r))
        vy, vz = va * cos(self.i) - 1, side * va * sin(self.i)
        vinf = sqrt(vy * vy + vz * vz)
        phase = asin(min(0.99, max(-0.99, vz / vinf / sin(self.I))))
        if branch == -1:
            phase = pi - phase
        omega = -pi / 2 - atan2(cos(self.I) * sin(phase), cos(phase))
        peri = phase - acos(1 / (1 + vinf**2 * self.R / mu))
        self.epoch = epoch
        return np.array([1.0, e, e, vinf, omega, peri, t, 0.0, 0.0])

    def arcs(self, x):
        a, b, c, d, p, q, t, h, k = x
        v = sqrt(self.s**2 - 2 * me / (self.r + a))
        V = sqrt(self.S**2 + d * d)
        y = state(-mu, self.r, v, self.i, t + b, pi + c, h / 12)
        z = state(me, self.R, V, self.I, p, q, k / 3)
        return y, z

    def residual(self, x):
        y, z = self.arcs(x)
        t = x[6]
        left = coast(y, self.epoch, t - 0.24)
        right = coast(z, self.epoch + t, -0.24)
        return left - right

    def cost(self, x):
        a, b, c, d, p, q, t, h, k = x
        v = sqrt(self.s**2 - 2 * me / (self.r + a))
        V = sqrt(self.S**2 + d * d)
        return 2 * (
            sqrt((v - self.v) ** 2 + 2 * v * self.v * (1 - cos(h / 12)))
            + sqrt((V - self.V) ** 2 + 2 * V * self.V * (1 - cos(k / 3)))
        )

    def solve(self, **kwargs):
        x0 = self.seed(**kwargs)
        r = minimize(
            self.cost,
            x0,
            method="SLSQP",
            constraints=[dict(type="eq", fun=self.residual)],
            bounds=[
                (0.75, 2),
                (None, None),
                (None, None),
                (0.1, 2),
                (None, None),
                (None, None),
                (0.7, 1.9),
                (-0.8, 0.8),
                (-1.5, 1.5),
            ],
            options=dict(ftol=5.0e-12, maxiter=45, eps=1.0e-7),
        )
        return r

    def build(self, x):
        y, z = self.arcs(x)
        a, b, c, d, p, q, t, h, k = x
        y0 = state(-mu, self.r, self.v, self.i, t + b, pi + c)
        zf = state(me, self.R, self.V, self.I, p, q)

        return np.r_[
            self.E,
            self.L,
            0,
            self.epoch,
            y0,
            y[3:] - y0[3:],
            np.zeros(3),
            zf[3:] - z[3:],
            t - 0.24,
            0.24,
        ]

    def refine(self, x):
        x = x.copy()
        for _ in range(10):
            res = self.residual(x)
            if np.linalg.norm(res) < 1e-13:
                break
            jac = np.array(
                [
                    (self.residual(x + delta) - res) * 1e7
                    for delta in np.eye(len(x)) * 1e-7
                ]
            ).T
            x -= np.linalg.lstsq(jac, res, rcond=1e-10)[0]
        return x


def verify(y):
    # Fast orbit screen. The official fitness performs full impact detection
    # on the assembled vector. Reuse an event-free integrator here.
    v0 = y[4:10].copy()
    i, j = int(y[0]), int(y[1])
    if not u.udp._match_orbit(u.state2earth(v0.reshape(2, 3)), *u.udp.earth_data[i]):
        return False
    v0[3:] += y[10:13]
    v1 = coast(v0, y[3], y[-2])
    v1[3:] += y[13:16]
    v2 = coast(v1, y[3] + y[-2], y[-1])
    v2[3:] += y[16:19]
    return bool(u.udp._match_orbit(u.state2moon(v2.reshape(2, 3)), *u.udp.moon_data[j]))


def generate(pairs, log, trials):
    t0 = time.time()
    writer = csv.writer(log)
    writer.writerow(
        [
            "trial",
            "E",
            "L",
            "start_utc_s",
            "elapsed_s",
            "side",
            "branch",
            "epoch",
            "converged",
            "nit",
            "residual",
            "dv_mps",
            "valid",
            "x",
        ]
    )
    n = 0
    table = []
    for E, L in pairs:
        s = Transfer(E, L)
        best = np.inf
        row = None
        for num, (side, branch, epoch) in enumerate(
            [(1, 1, 0), (1, -1, 0), (-1, 1, 1), (-1, -1, 2)]
        ):
            if num >= trials and row is not None:
                break
            r = s.solve(side=side, branch=branch, epoch=epoch)
            x = r.x
            if np.linalg.norm(s.residual(x)) < 1e-3:
                x = s.refine(x)
            err = np.linalg.norm(s.residual(x))
            y = s.build(x)
            valid = err < 1e-10 and verify(y) is not False
            dv = s.cost(x) * u.V / 2
            n += 1
            writer.writerow(
                [
                    n,
                    E,
                    L,
                    t0,
                    time.time() - t0,
                    side,
                    branch,
                    epoch,
                    r.success,
                    r.nit,
                    err,
                    dv,
                    valid,
                    " ".join(map(str, x)),
                ]
            )
            log.flush()
            if valid and dv < best:
                best = dv
                row = y
        if row is not None:
            table.append(row)
        else:
            print("Unsolved", E, L, flush=True)
    print("Generated", len(table), "transfers in", time.time() - t0, "s")
    return np.array(table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", default="trajectory/pairs.txt")
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--output", default="direct/direct")
    args = parser.parse_args()
    pairs = np.loadtxt(args.pairs, dtype=int, ndmin=2)
    with open(args.output + ".csv", "w", newline="") as f:
        t = generate(pairs, f, args.trials)
    np.savetxt(args.output + ".txt", t, fmt="%.17g")


if __name__ == "__main__":
    main()
