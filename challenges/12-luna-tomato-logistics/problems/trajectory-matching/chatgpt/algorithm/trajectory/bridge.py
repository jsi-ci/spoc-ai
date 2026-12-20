"""Two-ended shooting along solar-assisted coast arcs."""

import sys
import time
from math import cos, sin, sqrt

import heyoka as hy
import numpy as np

from trajectory.load import udp_module as u
from trajectory.pairs import E, M, base, de, dl
from trajectory.seeds import A, mu, par, pv

pd = base / "trajectory"
mat = np.eye(6).ravel()
me = u.MU_EARTH / u.L / u.V**2
ml = u.MU_MOON / u.L / u.V**2


def make_ta():
    global ta, fast
    ta = hy.taylor_adaptive(
        hy.var_ode_sys(u.bcp_dyn(), hy.var_args.vars), tol=1.0e-14, compact_mode=True
    )
    fast = hy.taylor_adaptive(u.bcp_dyn(), tol=1.0e-16)
    ta.pars[:] = fast.pars[:] = par


def flow(y, t):
    X, Y, Z, V, W, U = y
    tx = u.BCP_OMEGA_S * t
    q = cos(tx)
    s = sin(tx)
    xs = X - par[2] * q
    ys = Y - par[2] * s
    c = -par[1] / (xs * xs + ys * ys + Z * Z) ** 1.5
    k = -par[1] / par[2] ** 2
    a = -A / ((X + mu) ** 2 + Y * Y + Z * Z) ** 1.5
    b = -mu / ((X - A) ** 2 + Y * Y + Z * Z) ** 1.5
    return [
        V,
        W,
        U,
        2 * W + X + (X + mu) * a + (X - A) * b + xs * c + k * q,
        -2 * V + Y * (1 + a + b) + ys * c + k * s,
        Z * (a + b + c),
    ]


def arc(x, m, b, t, t1):
    w, O, i, r, e = x
    v = sqrt(2 * (m / r + e))
    y = pv(w, O, i, r, v, b)
    ta.state[:6] = y
    ta.state[6:] = mat
    ta.time = t
    ta.propagate_until(float(t1), max_steps=1800)
    if abs(ta.time - t1) > 1.0e-8:
        raise ValueError()
    # Endpoint derivatives wrt w, Omega, i, r, energy, epoch.
    X, Y, Z, V, W, U = y
    X -= b
    V -= Y
    W += X
    so, co = sin(O), cos(O)
    xdot, ydot, zdot = V * r / v, W * r / v, U * r / v
    xr, yr, zr = X / r, Y / r, Z / r
    c = -m / (v * v * r * r)
    J = np.array(
        [
            [xdot, -Y, so * Z, xr, 0],
            [ydot, X, -co * Z, yr, 0],
            [zdot, 0, -so * X + co * Y, zr, 0],
            [-xr * v + ydot, -W + X, so * U - co * Z, c * V + yr, V / (v * v)],
            [-yr * v - xdot, V + Y, -co * U - so * Z, c * W - xr, W / (v * v)],
            [-zr * v, 0, -so * V + co * W, c * U, U / (v * v)],
        ]
    )
    B = np.empty((6, 6))
    B[:, :5] = J
    B[:, 5] = -np.array(flow(y, t))
    return ta.state[:6].copy(), ta.state[6:].reshape(6, 6) @ B


def res(x):
    t0 = x[10]
    tf = x[11]
    t = 0.5 * (tf + t0)
    a, d = arc(x[:5], A, -mu, t0, t)
    b, f = arc(x[5:10], mu, A, tf, t)
    g = np.empty((6, 12))
    g[:, :5] = d[:, :5]
    g[:, 5:10] = -f[:, :5]
    g[:, 10] = d[:, 5]
    g[:, 11] = -f[:, 5]
    return a - b, g


def target(j, k):
    a, e, i = E[j]
    b, h, l = M[k]
    return np.array([i, a * (1 - e) / u.L, l, b * (1 - h) / u.L])


def dv(x):
    return u.V * (
        sqrt(2 * (A / x[3] + x[4]))
        - sqrt(2 * me / x[3])
        + sqrt(2 * (mu / x[8] + x[9]))
        - sqrt(2 * ml / x[8])
    )


def outbound(x, j, k):
    a, e, i = E[j]
    b, h, l = M[k]
    w, O, _, r, en, g, P, _, s, em, t, tf = x
    t %= 2 * np.pi / abs(par[3])
    y = pv(w, O, i, r, sqrt(me * (1 + e) / r), -mu)
    dep = pv(w, O, i, r, sqrt(2 * (A / r + en)), -mu)
    arr = pv(g, P, l, s, sqrt(2 * (mu / s + em)), A)
    end = pv(g, P, l, s, sqrt(ml * (1 + h) / s), A)
    D0 = np.subtract(dep[3:], y[3:])
    D2 = np.subtract(end[3:], arr[3:])
    return np.r_[
        j, k, 0.0, t, y, D0, np.zeros(3), D2, (tf - x[10]) / 2, (tf - x[10]) / 2
    ]


def check(row):
    return u.udp._validate_transfer(
        int(row[0]),
        int(row[1]),
        row[3],
        [list(row[4:7]), list(row[7:10])],
        row[10:19].reshape(3, 3),
        row[19:],
    )


const = [2, 3, 7, 8]
free = [0, 1, 4, 5, 6, 9, 10, 11]
scales = np.array([0.6, 0.6, 0.08, 0.6, 0.6, 0.04, 1.0, 1.0])


def correct(x, dest, steps=13, verbose=False):
    x = x.copy()
    for it in range(steps):
        if not (
            0 < x[11] - x[10] < 42 and -0.85 < x[4] < -0.05 and -0.15 < x[9] < 0.03
        ):
            return None
        try:
            d, H = res(x)
        except (ValueError, OverflowError):
            return None
        err = np.linalg.norm(d)
        if verbose:
            print(it, err, dv(x), x[11] - x[10], x[const])
        if not np.isfinite(err) or err > 2.0:
            return None
        delta = dest - x[const]
        if err < 2.0e-11 and not np.any(delta):
            return x
        J = H[:, free] * scales
        rhs = d + H[:, const] @ delta
        step = np.linalg.lstsq(J, -rhs, rcond=1e-14)[0]
        size = np.linalg.norm(step)
        if size > 2.0:
            return None
        f = min(1.0, 0.28 / max(1e-12, size))
        x[free] += f * scales * step
        x[const] += f * delta
        if f == 1:
            x[const] = dest
    return None


def read(files):
    a = np.vstack([np.load(f) for f in files])
    x = a[
        (a[:, 4] < -0.145)
        & (a[:, 4] > -0.82)
        & (a[:, 11] > 12.0)
        & (a[:, 11] < 35.0)
        & (a[:, 9] < -0.035),
        :12,
    ].copy()
    x[:, 11] += x[:, 10]
    return x


def near(x, t):
    i, r, l, s = t
    cost = (
        ((x[:, 2] - i) / 0.28) ** 2
        + ((x[:, 7] - l) / 0.32) ** 2
        + (np.log(x[:, 3] / r) / 0.45) ** 2
        + (np.log(x[:, 8] / s) / 0.26) ** 2
    )
    return cost


if __name__ == "__main__":
    make_ta()
    x = read(sys.argv[1:])
    print(len(x))
    start = time.time()
    pairs = np.loadtxt(pd / "pairs.txt", int)
    np.set_printoptions(precision=5, suppress=True)
    for j, k in pairs[:24]:
        dest = target(j, k)
        ids = np.argsort(near(x, dest))
        for idx, n in enumerate(ids[:12]):
            z = correct(x[n], dest, verbose=idx == j == 0)
            if z is None:
                continue
            row = outbound(z, j, k)
            r = check(row)
            if r:
                print(
                    j,
                    k,
                    idx,
                    n,
                    dv(z),
                    r[0] - de[j] - dl[k],
                    r[1],
                    time.time() - start,
                    flush=True,
                )
                break
        else:
            print(j, "failed", time.time() - start)
