"""Fast, SIMD-friendly re-implementation of the two pykep 2.6 primitives the official
evaluator uses: planet.keplerian.eph and the zero-revolution prograde Lambert problem.
Everything is plain Numba; `test_astro.py` checks it against pykep itself."""
import os
import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("MTB_DATA", os.path.join(HERE, "data/spoc/mining/candidates.txt"))
G = 6.67430e-11
MU = G * (8.98266512e-2 * 1.989e30)
DAY = 86400.0
T_END = 1827.0
FM = {"nsz", "arcp", "contract", "afn", "reassoc"}      # fast-math but NaN-safe

_d = np.loadtxt(DATA)
MASS = _d[:, 7].copy()
MAT = _d[:, 8].astype(np.int64)
SMA, ECC, INC, RAAN, ARGP, M0 = (_d[:, k].copy() for k in range(1, 7))
MEANMO = np.sqrt(MU / SMA**3)


def _elements():
    cO, sO, ci, si, cw, sw = np.cos(RAAN), np.sin(RAAN), np.cos(INC), np.sin(INC), np.cos(ARGP), np.sin(ARGP)
    P = np.stack([cO * cw - sO * sw * ci, sO * cw + cO * sw * ci, sw * si], 1) * SMA[:, None]
    Q = np.stack([-cO * sw - sO * cw * ci, -sO * sw + cO * cw * ci, cw * si], 1) * (SMA * np.sqrt(1 - ECC**2))[:, None]
    # row: n*day, M0, e, n, Px,Py,Pz, Qx,Qy,Qz
    return np.column_stack([MEANMO * DAY, M0, ECC, MEANMO, P, Q])


EL = _elements()


@njit(fastmath=FM, error_model="numpy", inline="always")
def _sincos(x):
    x = x - 6.283185307179586 * np.floor(x * 0.15915494309189535 + 0.5)
    h = 0.25 * x
    z = h * h
    s = h * (1 + z * (-1/6 + z * (1/120 + z * (-1/5040 + z * (1/362880 + z * (-1/39916800 + z * (1/6227020800 - z/1307674368000)))))))
    c = 1 + z * (-0.5 + z * (1/24 + z * (-1/720 + z * (1/40320 + z * (-1/3628800 + z * (1/479001600 + z * (-1/87178291200 + z/20922789888000)))))))
    s2 = 2 * s * c
    c2 = 1 - 2 * s * s
    return 2 * s2 * c2, 1 - 2 * s2 * s2


@njit(fastmath=FM, error_model="numpy", inline="always")
def _eph(nd, m0, e, n, px, py, pz, qx, qy, qz, t):
    sM, cM = _sincos(m0 + nd * t)
    d = e * sM                                            # E = M + d, |d| <~ 0.01
    for _ in range(3):
        d2 = d * d
        sd = d * (1 - d2 * (1/6 - d2 * (1/120 - d2 / 5040)))
        cd = 1 - d2 * (0.5 - d2 * (1/24 - d2 / 720))
        sE = sM * cd + cM * sd
        cE = cM * cd - sM * sd
        d = d - (d - e * sE) / (1 - e * cE)
    d2 = d * d
    sd = d * (1 - d2 * (1/6 - d2 * (1/120 - d2 / 5040)))
    cd = 1 - d2 * (0.5 - d2 * (1/24 - d2 / 720))
    sE = sM * cd + cM * sd
    cE = cM * cd - sM * sd
    k = n / (1 - e * cE)
    u = cE - e
    return (u*px + sE*qx, u*py + sE*qy, u*pz + sE*qz,
            k*(cE*qx - sE*px), k*(cE*qy - sE*py), k*(cE*qz - sE*pz))


@njit(fastmath=FM, error_model="numpy", inline="always")
def _tof_terms(x, lam):
    y = np.sqrt(1 - lam * lam * (1 - x * x))
    eta = y - lam * x
    z = 0.5 * (1 - lam - x * eta)
    # 2F1(3,1;5/2;z) = (1-z)^(-3/2) * 2F1(-1/2,3/2;5/2;z)
    f = C20
    f = C19 + z*f; f = C18 + z*f; f = C17 + z*f; f = C16 + z*f; f = C15 + z*f; f = C14 + z*f; f = C13 + z*f
    f = C12 + z*f; f = C11 + z*f; f = C10 + z*f; f = C9 + z*f; f = C8 + z*f; f = C7 + z*f; f = C6 + z*f
    f = C5 + z*f; f = C4 + z*f; f = C3 + z*f; f = C2 + z*f; f = C1 + z*f; f = 1 + z*f
    o = 1 - z
    q = (4/3) * f / (o * np.sqrt(o))
    return 0.5 * eta * (eta * eta * q + 4 * lam), y


def _coef():
    c = [1.0]
    for n in range(24):
        c.append(c[-1] * (-0.5 + n) * (1.5 + n) / ((2.5 + n) * (n + 1)))
    return c


(_, C1, C2, C3, C4, C5, C6, C7, C8, C9, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C20) = _coef()[:21]


@njit(fastmath=FM, error_model="numpy", inline="always")
def _house(x, lam, T):
    t, y = _tof_terms(x, lam)
    l2 = lam * lam
    l3 = l2 * lam
    iy = 1 / y
    iu = 1 / (1 - x * x)
    d1 = iu * (3 * t * x - 2 + 2 * l3 * x * iy)
    d2 = iu * (3 * t + 5 * x * d1 + 2 * (1 - l2) * l3 * iy * iy * iy)
    d3 = iu * (7 * x * d2 + 8 * d1 - 6 * (1 - l2) * l2 * l3 * x * iy * iy * iy * iy * iy)
    de = t - T
    return x - de * (d1 * d1 - 0.5 * de * d2) / (d1 * (d1 * d1 - de * d2) + d3 * de * de * (1/6))


@njit(fastmath=FM, error_model="numpy", inline="always")
def _dv(x1, y1, z1, u1, v1, w1, x2, y2, z2, u2, v2, w2, tof):
    """DV1, DV2 [m/s] of the prograde 0-rev Lambert arc; tof in days."""
    r1 = np.sqrt(x1*x1 + y1*y1 + z1*z1)
    r2 = np.sqrt(x2*x2 + y2*y2 + z2*z2)
    dx = x2 - x1; dy = y2 - y1; dz = z2 - z1
    c = np.sqrt(dx*dx + dy*dy + dz*dz)
    s = 0.5 * (r1 + r2 + c)
    hx = y1*z2 - z1*y2; hy = z1*x2 - x1*z2; hz = x1*y2 - y1*x2
    sg = 1.0 if hz >= 0 else -1.0
    ih = sg / np.sqrt(hx*hx + hy*hy + hz*hz)
    hx *= ih; hy *= ih; hz *= ih
    l2 = 1 - c / s
    al = np.sqrt(l2 if l2 > 0 else 0.0)
    lam = sg * al
    T = np.sqrt(2 * MU / (s * s * s)) * (tof * 86400.0)
    ac = np.sqrt(1 - al) * (1.5707288 + al * (-0.2121144 + al * (0.0742610 - 0.0187293 * al)))
    ac = ac if hz * ih * sg >= 0 and sg > 0 else 3.141592653589793 - ac
    T0 = ac + lam * np.sqrt(1 - l2)
    T1 = (2/3) * (1 - lam * l2)
    q = (T0 / T - 1) / (T0 / T1 - 1)
    q = q if q < 0.97 else 0.97
    q = q if q > -0.6 else -0.6
    hy_ = 1 + 2.5 * T1 * (T1 - T) / (T * (1 - lam * l2 * l2))       # fast (hyperbolic) arcs
    q = q if T > T1 else hy_
    x = _house(q, lam, T)
    xp = _house(x, lam, T)
    x = _house(xp, lam, T)
    conv = abs(x - xp) < 1e-5                            # last step tiny <=> converged (4th order)
    y = np.sqrt(1 - l2 * (1 - x * x))
    ga = np.sqrt(0.5 * MU * s)
    rho = (r1 - r2) / c
    sig = np.sqrt(1 - rho * rho)
    p = lam * y - x
    m = rho * (lam * y + x)
    i1 = 1 / r1; i2 = 1 / r2
    a1 = ga * (p - m) * i1 * i1                          # radial / r -> multiplies position vector
    a2 = -ga * (p + m) * i2 * i2
    vt = ga * sig * (y + lam * x)
    b1 = vt * i1 * i1
    b2 = vt * i2 * i2
    ex = a1*x1 + b1*(hy*z1 - hz*y1) - u1
    ey = a1*y1 + b1*(hz*x1 - hx*z1) - v1
    ez = a1*z1 + b1*(hx*y1 - hy*x1) - w1
    fx = a2*x2 + b2*(hy*z2 - hz*y2) - u2
    fy = a2*y2 + b2*(hz*x2 - hx*z2) - v2
    fz = a2*z2 + b2*(hx*y2 - hy*x2) - w2
    bad = 0.0 if (sg > 0 and conv) else 1e7                         # transfer angles > 180 deg are never useful here
    return np.sqrt(ex*ex + ey*ey + ez*ez) + bad, np.sqrt(fx*fx + fy*fy + fz*fz)


@njit(fastmath=FM, error_model="numpy", cache=True)
def eph1(i, t):
    e = EL[i]
    return _eph(e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], e[8], e[9], t)


@njit(fastmath=FM, error_model="numpy", cache=True)
def eph_batch(el, idx, t, out, n):
    """out[6, n] <- state of asteroid idx[k] at t[k]."""
    for k in range(n):
        j = idx[k]
        a = _eph(el[j, 0], el[j, 1], el[j, 2], el[j, 3], el[j, 4], el[j, 5], el[j, 6], el[j, 7], el[j, 8], el[j, 9], t[k])
        out[0, k] = a[0]; out[1, k] = a[1]; out[2, k] = a[2]; out[3, k] = a[3]; out[4, k] = a[4]; out[5, k] = a[5]


@njit(fastmath=FM, error_model="numpy", cache=True)
def dv_pairs(A, B, tof, out, n):
    """Total DV [m/s] for n departure/arrival state pairs (SoA 6xn)."""
    a0 = A[0]; a1 = A[1]; a2 = A[2]; a3 = A[3]; a4 = A[4]; a5 = A[5]
    b0 = B[0]; b1 = B[1]; b2 = B[2]; b3 = B[3]; b4 = B[4]; b5 = B[5]
    for k in range(n):
        p, q = _dv(a0[k], a1[k], a2[k], a3[k], a4[k], a5[k], b0[k], b1[k], b2[k], b3[k], b4[k], b5[k], tof[k])
        d = p + q
        out[k] = d if d < 1e7 else 1e7


@njit(fastmath=FM, error_model="numpy", cache=True)
def dv_one2many(a, B, tof, out, n):
    b0 = B[0]; b1 = B[1]; b2 = B[2]; b3 = B[3]; b4 = B[4]; b5 = B[5]
    x, y, z, u, v, w = a
    for k in range(n):
        p, q = _dv(x, y, z, u, v, w, b0[k], b1[k], b2[k], b3[k], b4[k], b5[k], tof[k])
        d = p + q
        out[k] = d if d < 1e7 else 1e7


@njit(fastmath=FM, error_model="numpy", inline="always")
def gather(el, idx, k, E):
    """E[10, k] <- orbital rows of asteroids idx[:k] (structure of arrays, so later loops vectorize)."""
    for c in range(k):
        for q in range(10):
            E[q, c] = el[idx[c], q]


@njit(fastmath=FM, error_model="numpy", cache=True)
def dv_fan(a, E, s, tof, out, k):
    """DV from state a (at time s) to k gathered targets with times of flight tof[k]."""
    x, y, z, u, v, w = a
    for c in range(k):
        t = tof[c]
        b = _eph(E[0, c], E[1, c], E[2, c], E[3, c], E[4, c], E[5, c], E[6, c], E[7, c], E[8, c], E[9, c], s + t)
        p, q = _dv(x, y, z, u, v, w, b[0], b[1], b[2], b[3], b[4], b[5], t)
        d = p + q
        out[c] = d if d < 1e7 else 1e7


@njit(fastmath=FM, error_model="numpy", cache=True)
def dv_fan_in(b, E, a_t, tof, out, k):
    """DV from k gathered origins (departing at a_t - tof) into the state b at time a_t."""
    x, y, z, u, v, w = b
    for c in range(k):
        t = tof[c]
        a = _eph(E[0, c], E[1, c], E[2, c], E[3, c], E[4, c], E[5, c], E[6, c], E[7, c], E[8, c], E[9, c], a_t - t)
        p, q = _dv(a[0], a[1], a[2], a[3], a[4], a[5], x, y, z, u, v, w, t)
        d = p + q
        out[c] = d if d < 1e7 else 1e7


@njit(fastmath=FM, error_model="numpy", cache=True)
def leg_dv(i, s, j, a):
    e = eph1(i, s); f = eph1(j, a)
    p, q = _dv(e[0], e[1], e[2], e[3], e[4], e[5], f[0], f[1], f[2], f[3], f[4], f[5], a - s)
    d = p + q
    return d if d < 1e7 else 1e7
