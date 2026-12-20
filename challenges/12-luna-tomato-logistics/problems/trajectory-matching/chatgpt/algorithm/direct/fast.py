"""Minimum-time direct arcs with a lower limit on delivered mass, before destination caps."""

import argparse
import csv
import time
from math import acos, asin, atan2, cos, exp, log, pi, sin, sqrt

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq, minimize

from direct.solve import Transfer, coast, me, mu, state, u, verify


class Express(Transfer):
    def __init__(self, E, L, kg=696):
        super().__init__(E, L)
        self.max_dv = 311 * u.pk.G0 * log(5000 / (500 + kg + 0.001)) / u.V
        self.required = kg
        self.cut = 0.11

    def seed(self, side=1, branch=1, epoch=0):
        self.epoch = epoch

        def speeds(w):
            # w is the squared speed at r = 1 on an Earth-centred conic.
            v = sqrt(self.s**2 + w - 2 * me)
            vy = v * self.r * cos(self.i) - 1
            vz = side * v * self.r * sin(self.i)
            vx = sqrt(max(0, w - (v * self.r) ** 2))
            return v, vx, vy, vz

        def excess(w):
            v, vx, vy, vz = speeds(w)
            return (
                v
                - self.v
                + sqrt(self.S**2 + vx * vx + vy * vy + vz * vz)
                - self.V
                - self.max_dv
            )

        w0 = 2 * me * self.r / (1 + self.r)
        w = brentq(excess, w0, 40) if excess(w0) < 0 else w0 + 0.01
        v, vx, vy, vz = speeds(w)
        p = (v * self.r) ** 2 / me
        c = pi - acos(max(-1, min(1, (p - 1) / (p / self.r - 1))))
        b = 0
        if side == -1:
            c += pi
            b += pi

        def dt(s):
            r = self.r + (1 - self.r) * s * s
            return 2 * sqrt(1 - self.r) * r / sqrt(2 * me + (w - 2 * me) * (r + self.r))

        t = quad(dt, 0.0, 1.0)[0]
        d = sqrt(vx * vx + vy * vy + vz * vz)
        phase = asin(min(0.999, max(-0.999, vz / d / sin(self.I))))
        if branch == -1:
            phase = pi - phase
        omega = atan2(vy, vx) - atan2(cos(self.I) * sin(phase), cos(phase))
        peri = phase - acos(1 / (1 + d * d * self.R / mu))
        return np.array([w, b, c, d, omega, peri, t, 0.0, 0.0])

    def arcs(self, x):
        w, b, c, d, p, q, t, h, k = x
        v = sqrt(self.s**2 + w - 2 * me)
        V = sqrt(self.S**2 + d * d)
        y = state(-mu, self.r, v, self.i, t + b, pi + c, h / 12)
        z = state(me, self.R, V, self.I, p, q, k / 3)
        return y, z

    def residual(self, x):
        y, z = self.arcs(x)
        t = x[6]
        return coast(y, self.epoch, t - self.cut) - coast(z, self.epoch + t, -self.cut)

    def cost(self, x):
        w, b, c, d, p, q, t, h, k = x
        v = sqrt(self.s**2 + w - 2 * me)
        V = sqrt(self.S**2 + d * d)
        return sqrt((v - self.v) ** 2 + 2 * v * self.v * (1 - cos(h / 12))) + sqrt(
            (V - self.V) ** 2 + 2 * V * self.V * (1 - cos(k / 3))
        )

    def solve(self, **kwargs):
        x0 = self.seed(**kwargs)
        return minimize(
            lambda x: x[6],
            x0,
            method="SLSQP",
            constraints=[
                dict(type="eq", fun=self.residual),
                dict(type="ineq", fun=lambda x: self.max_dv - self.cost(x)),
            ],
            bounds=[
                (0.01, 30),
                (None, None),
                (None, None),
                (0.1, 6),
                (None, None),
                (None, None),
                (0.14, 1.9),
                (-0.8, 0.8),
                (-1.5, 1.5),
            ],
            options=dict(ftol=5.0e-12, maxiter=45, eps=1.0e-7),
        )

    def build(self, x):
        y = super().build(x)
        y[-2:] = [x[6] - self.cut, self.cut]
        return y


def generate(pairs, kg=696.0, trials=1, log=None):
    t0 = time.time()
    if log is not None:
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
                "kg",
                "days",
                "valid",
                "x",
            ]
        )
    n = 0
    table = []
    for E, L in pairs:
        s = Express(E, L, kg)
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
            dv = s.cost(x) * u.V
            mass = 5000 * exp(-dv / 311 / u.pk.G0) - 500
            days = x[6] * u.T / 86400
            valid = err < 1e-10 and mass >= kg and verify(y)
            n += 1
            if log is not None:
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
                        mass,
                        days,
                        valid,
                        " ".join(map(str, x)),
                    ]
                )
                log.flush()
            if valid and days < best:
                best = days
                row = y
        if row is not None:
            table.append(row)
        else:
            print("Unsolved", E, L, flush=True)
    print("Generated", len(table), "fast transfers in", time.time() - t0, "s")
    return np.array(table).reshape(-1, 21)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", required=True)
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--kg", type=float, default=696.0)
    parser.add_argument("--output", default="direct/fast")
    args = parser.parse_args()
    pairs = np.loadtxt(args.pairs, dtype=int, ndmin=2)[:, :2]
    with open(args.output + ".csv", "w", newline="") as f:
        t = generate(pairs, args.kg, args.trials, f)
    np.savetxt(args.output + ".txt", t, fmt="%.17g")


if __name__ == "__main__":
    main()
