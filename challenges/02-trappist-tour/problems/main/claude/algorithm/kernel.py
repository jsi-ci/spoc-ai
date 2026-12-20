"""
Fast numba re-implementation of the official Trappist-Tour evaluator plus the
astrodynamics primitives the search needs (multi-revolution Lambert, Kepler
propagation, fly-by, ephemerides).

It is only ever used as a *search* kernel: every solution that is archived or
reported is re-evaluated with the official ESA code (official/trappist_tour_udp.py).
"""
import math
import numpy as np
from numba import njit

# ---- constants: identical to the official evaluator ------------------------------
AU = 149597870691.0   # pykep 2.x value
DAY = 86400.0
DEG2RAD = math.pi / 180.0
G = 6.67430E-11
SM = 1.989E30
EM = 5.9722E24
MS = 8.98266512E-2 * SM
MU = G * MS
R_SAFE = 10 * 83484000.0
R_START = 10 * AU
V_START = 1e4
R_PL = 6378137.0
MASSES = np.array([1.36004499e+00, 1.29688971e+00, 3.85884170e-01, 6.88627613e-01,
                   1.03510927e+00, 1.31679654e+00, 3.20988718e-01]) * EM
MUP = G * MASSES
_el = np.array([
    [0.01154035, 0.0158073, 0.02226718, 0.02926548, 0.0385054, 0.04683828, 0.06191385],
    [0.00455247, 0.00107698, 0.00624362, 0.00577129, 0.00861154, 0.00400202, 0.00378361],
    [1.1, 1.3, 0.5, -0.3, 0.01, 1.2, 2.3],
    [238.35940145, 221.02196847, 90.26523049, 164.16001523, 171.42668515, 166.63349296, 282.808809],
    [126.22225948, 80.78036351, 147.44525146, 315.09376191, 179.82855007, 25.31242216, 176.19682451],
    [33.40998384, -89.79506054, -28.38482427, 45.00185452, -145.16404128, 12.59883066, -12.12072197]]).T
EL = _el.copy()
EL[:, 0] *= AU
EL[:, 2:] *= DEG2RAD
PER = 2 * np.pi * np.sqrt(EL[:, 0] ** 3 / MU) / DAY      # planet periods, days
NMOT = np.sqrt(MU / EL[:, 0] ** 3)                        # rad/s


def _pq():
    P = np.zeros((7, 3)); Q = np.zeros((7, 3))
    for i in range(7):
        a, e, inc, W, w, M = EL[i]
        cW, sW, cw, sw, ci, si = np.cos(W), np.sin(W), np.cos(w), np.sin(w), np.cos(inc), np.sin(inc)
        P[i] = [cW * cw - sW * sw * ci, sW * cw + cW * sw * ci, sw * si]
        Q[i] = [-cW * sw - sW * cw * ci, -sW * sw + cW * cw * ci, cw * si]
    return P, Q


PV, QV = _pq()
NJ = dict(cache=True, fastmath=False, error_model='numpy')


@njit(**NJ)
def eph(k, t):
    """planet k at t days after T_START -> (x,y,z,vx,vy,vz) SI"""
    a = EL[k, 0]; e = EL[k, 1]
    M = EL[k, 5] + NMOT[k] * t * DAY
    M = M % (2 * math.pi)
    E = M + e * math.sin(M)
    for _ in range(12):
        d = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= d
        if abs(d) < 1e-15:
            break
    cE = math.cos(E); sE = math.sin(E)
    b = math.sqrt(1 - e * e)
    x = a * (cE - e); y = a * b * sE
    f = NMOT[k] * a / (1 - e * cE)
    vx = -f * sE; vy = f * b * cE
    return (PV[k, 0] * x + QV[k, 0] * y, PV[k, 1] * x + QV[k, 1] * y, PV[k, 2] * x + QV[k, 2] * y,
            PV[k, 0] * vx + QV[k, 0] * vy, PV[k, 1] * vx + QV[k, 1] * vy, PV[k, 2] * vx + QV[k, 2] * vy)


@njit(**NJ)
def kepler(x, y, z, vx, vy, vz, dt):
    """two-body propagation by dt seconds (elliptic multi-rev safe / hyperbolic)"""
    r0 = math.sqrt(x * x + y * y + z * z)
    v2 = vx * vx + vy * vy + vz * vz
    rv = x * vx + y * vy + z * vz
    alpha = 2 / r0 - v2 / MU
    sm = math.sqrt(MU)
    s0 = rv / sm
    if alpha > 0:
        a = 1 / alpha
        sa = math.sqrt(a)
        n = sm / (a * sa)
        DM = n * dt
        k = math.floor(DM / (2 * math.pi))
        Mr = DM - k * 2 * math.pi
        c1 = s0 / sa; c2 = 1 - r0 / a
        # solve Mr = E + c1(1-cosE) - c2 sinE, monotone; bracketed newton on [0,2pi]
        lo = 0.0; hi = 2 * math.pi
        E = Mr + c2 * math.sin(Mr) - c1 * (1 - math.cos(Mr))
        if E < lo or E > hi:
            E = Mr
        for _ in range(60):
            sE = math.sin(E); cE = math.cos(E)
            f = E + c1 * (1 - cE) - c2 * sE - Mr
            if f > 0:
                hi = E
            else:
                lo = E
            fp = 1 + c1 * sE - c2 * cE
            d = f / fp if fp > 1e-14 else 1e9
            En = E - d
            if not (lo <= En <= hi):
                En = 0.5 * (lo + hi)
            if abs(En - E) < 1e-14 * (1 + abs(E)):
                E = En
                break
            E = En
        sE = math.sin(E); cE = math.cos(E)
        r = a + (r0 - a) * cE + s0 * sa * sE
        F = 1 - a / r0 * (1 - cE)
        GG = a * s0 / sm * (1 - cE) + r0 * math.sqrt(a / MU) * sE
        Ft = -math.sqrt(MU * a) / (r * r0) * sE
        Gt = 1 - a / r * (1 - cE)
    else:
        a = 1 / alpha
        sa = math.sqrt(-a)
        N = math.sqrt(MU / (-a) ** 3) * dt
        c1 = s0 / sa; c2 = 1 - r0 / a
        H = math.asinh(N / max(c2, 1e-3)) if N < 50 else math.log(2 * N / c2)
        lo = -1e3; hi = 1e3
        for _ in range(100):
            sh = math.sinh(H); ch = math.cosh(H)
            f = -H + c1 * (ch - 1) + c2 * sh - N
            if f > 0:
                hi = min(hi, H)
            else:
                lo = max(lo, H)
            fp = -1 + c1 * sh + c2 * ch
            d = f / fp if abs(fp) > 1e-300 else 1.0
            if d > 2: d = 2.0
            if d < -2: d = -2.0
            Hn = H - d
            if not (lo <= Hn <= hi):
                Hn = 0.5 * (lo + hi)
            if abs(Hn - H) < 1e-14 * (1 + abs(H)):
                H = Hn
                break
            H = Hn
        sh = math.sinh(H); ch = math.cosh(H)
        r = a + (r0 - a) * ch + s0 * sa * sh
        F = 1 - a / r0 * (1 - ch)
        GG = a * s0 / sm * (1 - ch) + r0 * math.sqrt(-a / MU) * sh
        Ft = -math.sqrt(MU * (-a)) / (r * r0) * sh
        Gt = 1 - a / r * (1 - ch)
    return (F * x + GG * vx, F * y + GG * vy, F * z + GG * vz,
            Ft * x + Gt * vx, Ft * y + Gt * vy, Ft * z + Gt * vz)


# ---------------------------------------------------------------- Lambert (Izzo)
@njit(**NJ)
def _hyp(z):
    Sj = 1.0; Cj = 1.0; err = 1.0; j = 0
    while err > 1e-11 and j < 200:
        Cj1 = Cj * (3.0 + j) * (1.0 + j) / (2.5 + j) * z / (j + 1)
        Sj1 = Sj + Cj1
        err = abs(Cj1)
        Sj = Sj1; Cj = Cj1; j += 1
    return Sj


@njit(**NJ)
def _x2tof(x, N, lam):
    dist = abs(x - 1)
    l2 = lam * lam
    if 0.01 < dist < 0.2:
        a = 1.0 / (1.0 - x * x)
        if a > 0:
            alfa = 2.0 * math.acos(x)
            beta = 2.0 * math.asin(math.sqrt(l2 / a))
            if lam < 0: beta = -beta
            return (a * math.sqrt(a) * ((alfa - math.sin(alfa)) - (beta - math.sin(beta)) + 2.0 * math.pi * N)) / 2.0
        else:
            alfa = 2.0 * math.acosh(x)
            beta = 2.0 * math.asinh(math.sqrt(-l2 / a))
            if lam < 0: beta = -beta
            return (-a * math.sqrt(-a) * ((beta - math.sinh(beta)) - (alfa - math.sinh(alfa)))) / 2.0
    E = x * x - 1.0
    rho = abs(E)
    z = math.sqrt(1 + l2 * E)
    if dist < 0.01:
        eta = z - lam * x
        S1 = 0.5 * (1.0 - lam - x * eta)
        Q = 4.0 / 3.0 * _hyp(S1)
        t = (eta ** 3 * Q + 4.0 * lam * eta) / 2.0
        if N > 0: t += N * math.pi / rho ** 1.5
        return t
    y = math.sqrt(rho)
    g = x * z - lam * E
    if E < 0:
        g = min(1.0, max(-1.0, g))
        d = N * math.pi + math.acos(g)
    else:
        d = math.log(y * (z - lam * x) + g)
    return (x - lam * z - d / y) / E


@njit(**NJ)
def _dT(x, T, lam):
    l2 = lam * lam; l3 = l2 * lam
    u = 1.0 - x * x
    y = math.sqrt(1.0 - l2 * u)
    y2 = y * y; y3 = y2 * y
    D1 = 1.0 / u * (3.0 * T * x - 2.0 + 2.0 * l3 * x / y)
    D2 = 1.0 / u * (3.0 * T + 5.0 * x * D1 + 2.0 * (1.0 - l2) * l3 / y3)
    D3 = 1.0 / u * (7.0 * x * D2 + 8.0 * D1 - 6.0 * (1.0 - l2) * l2 * l3 * x / y3 / y2)
    return D1, D2, D3


@njit(**NJ)
def _house(T, x0, N, lam, eps, itmax):
    for _ in range(itmax):
        tof = _x2tof(x0, N, lam)
        D1, D2, D3 = _dT(x0, tof, lam)
        dl = tof - T
        D12 = D1 * D1
        xn = x0 - dl * (D12 - dl * D2 / 2.0) / (D1 * (D12 - dl * D2) + D3 * dl * dl / 6.0)
        err = abs(x0 - xn)
        x0 = xn
        if not (x0 > -1.0):
            return np.nan
        if err < eps:
            break
    return x0


@njit(**NJ)
def lambert(x1, y1, z1, x2, y2, z2, tof, N, right):
    """direct (counter-clockwise) Lambert arc; N revolutions, left(0)/right(1) branch.
    returns ok, v1, v2"""
    R1 = math.sqrt(x1 * x1 + y1 * y1 + z1 * z1)
    R2 = math.sqrt(x2 * x2 + y2 * y2 + z2 * z2)
    c = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2 + (z2 - z1) ** 2)
    s = 0.5 * (c + R1 + R2)
    a1 = x1 / R1; a2 = y1 / R1; a3 = z1 / R1
    b1 = x2 / R2; b2 = y2 / R2; b3 = z2 / R2
    h1 = a2 * b3 - a3 * b2; h2 = a3 * b1 - a1 * b3; h3 = a1 * b2 - a2 * b1
    hn = math.sqrt(h1 * h1 + h2 * h2 + h3 * h3)
    if hn == 0 or h3 == 0:
        return False, 0., 0., 0., 0., 0., 0.
    h1 /= hn; h2 /= hn; h3 /= hn
    l2 = 1.0 - c / s
    lam = math.sqrt(max(l2, 0.0))
    if h3 < 0:
        lam = -lam
        h1 = -h1; h2 = -h2; h3 = -h3
    # tangential unit vectors (it = h x ir, with h pointing up)
    p1 = h2 * a3 - h3 * a2; p2 = h3 * a1 - h1 * a3; p3 = h1 * a2 - h2 * a1
    q1 = h2 * b3 - h3 * b2; q2 = h3 * b1 - h1 * b3; q3 = h1 * b2 - h2 * b1
    l3 = lam * l2
    T = math.sqrt(2.0 * MU / (s * s * s)) * tof
    T00 = math.acos(lam) + lam * math.sqrt(1.0 - l2)
    if N == 0:
        T1 = 2.0 / 3.0 * (1.0 - l3)
        if T >= T00:
            x = -(T - T00) / (T - T00 + 4)
        elif T <= T1:
            x = T1 * (T1 - T) / (2.0 / 5.0 * (1 - l2 * l3) * T) + 1
        else:
            x = (T / T00) ** (0.69314718055994529 / math.log(T1 / T00)) - 1.0
        x = _house(T, x, 0, lam, 1e-5, 15)
    else:
        T0N = T00 + N * math.pi
        if T < N * math.pi:
            return False, 0., 0., 0., 0., 0., 0.
        if T < T0N:
            # minimum time check (Halley on dT/dx)
            xo = 0.0; Tm = T0N
            for _ in range(13):
                D1, D2, D3 = _dT(xo, Tm, lam)
                if D1 == 0: break
                xn = xo - D1 * D2 / (D2 * D2 - D1 * D3 / 2.0)
                err = abs(xo - xn)
                xo = xn
                if not (-1 < xo < 1):
                    return False, 0., 0., 0., 0., 0., 0.
                Tm = _x2tof(xo, N, lam)
                if err < 1e-13: break
            if Tm > T:
                return False, 0., 0., 0., 0., 0., 0.
        if right == 0:
            tmp = ((N * math.pi + math.pi) / (8.0 * T)) ** (2.0 / 3.0)
        else:
            tmp = ((8.0 * T) / (N * math.pi)) ** (2.0 / 3.0)
        x = (tmp - 1) / (tmp + 1)
        x = _house(T, x, N, lam, 1e-8, 15)
        if not (-1 < x < 1):
            return False, 0., 0., 0., 0., 0., 0.
    if not (x > -1):
        return False, 0., 0., 0., 0., 0., 0.
    gam = math.sqrt(MU * s / 2.0)
    rho = (R1 - R2) / c
    sig = math.sqrt(max(0.0, 1 - rho * rho))
    y = math.sqrt(1.0 - l2 + l2 * x * x)
    vr1 = gam * ((lam * y - x) - rho * (lam * y + x)) / R1
    vr2 = -gam * ((lam * y - x) + rho * (lam * y + x)) / R2
    vt = gam * sig * (y + lam * x)
    vt1 = vt / R1; vt2 = vt / R2
    return (True, vr1 * a1 + vt1 * p1, vr1 * a2 + vt1 * p2, vr1 * a3 + vt1 * p3,
            vr2 * b1 + vt2 * q1, vr2 * b2 + vt2 * q2, vr2 * b3 + vt2 * q3)


@njit(**NJ)
def flyby(vx, vy, vz, px, py, pz, rp, beta, mup):
    wx = vx - px; wy = vy - py; wz = vz - pz
    w2 = wx * wx + wy * wy + wz * wz
    w = math.sqrt(w2)
    ecc = 1 + rp / mup * w2
    sd2 = 1.0 / ecc
    cd = 1 - 2 * sd2 * sd2
    sd = 2 * sd2 * math.sqrt(1 - sd2 * sd2)
    ix = wx / w; iy = wy / w; iz = wz / w
    jx = iy * pz - iz * py; jy = iz * px - ix * pz; jz = ix * py - iy * px
    jn = math.sqrt(jx * jx + jy * jy + jz * jz)
    jx /= jn; jy /= jn; jz /= jn
    kx = iy * jz - iz * jy; ky = iz * jx - ix * jz; kz = ix * jy - iy * jx
    cb = math.cos(beta) * sd; sb = math.sin(beta) * sd
    return (px + w * (cd * ix + cb * jx + sb * kx),
            py + w * (cd * iy + cb * jy + sb * ky),
            pz + w * (cd * iz + cb * jz + sb * kz))


@njit(**NJ)
def peri_violation(x, y, z, vx, vy, vz, dt):
    """port of _check_distance: returns R_SAFE - rp if the periapsis is passed, else -1e17.
    dt in days"""
    r = math.sqrt(x * x + y * y + z * z)
    v2 = vx * vx + vy * vy + vz * vz
    rv = x * vx + y * vy + z * vz
    al = 2 / r - v2 / MU
    hx = y * vz - z * vy; hy = z * vx - x * vz; hz = x * vy - y * vx
    p = (hx * hx + hy * hy + hz * hz) / MU
    e = math.sqrt(max(0.0, 1 - p * al))
    rp = p / (1 + e)
    viol = R_SAFE - rp
    a = abs(1 / al)
    per = 2 * math.pi * math.sqrt(a * a * a / MU) / DAY
    if dt > per:
        return viol
    n = 2 * math.pi / (per * DAY)
    if al > 0:
        # eccentric anomaly at start and time to next periapsis
        E0 = math.atan2(rv / math.sqrt(MU * a), 1 - r / a)
        M0 = E0 - e * math.sin(E0)
        tp = (-M0 if M0 <= 0 else 2 * math.pi - M0) / n / DAY
        return viol if dt > tp else -1e17
    if rv > 0:
        return -1e17
    if dt > per / 2:          # same (conservative) rule as the official code
        return viol
    sH = -rv / math.sqrt(MU * a) / e     # = sinh(|H|)
    H = math.asinh(sH)
    tp = (e * sH - H) / n / DAY
    return viol if dt > tp else -1e17


@njit(**NJ)
def fitness(x, seq, eps, dvs):
    """x: 27 continuous variables, seq: int array(7). eps: smoothing of |dv| [m/s].
    dvs (len 7) receives the individual impulses. Returns DV, T, violation[m]"""
    u = x[0]; v = x[1]
    th = 2 * math.pi * u
    ph = math.acos(2 * v - 1) - math.pi / 2
    rx = R_START * math.cos(ph) * math.cos(th)
    ry = R_START * math.cos(ph) * math.sin(th)
    rz = R_START * math.sin(ph)
    t = x[2]
    k = seq[0]
    ax, ay, az, pvx, pvy, pvz = eph(k, t)
    ok, b1, b2, b3, e1, e2, e3 = lambert(rx, ry, rz, ax, ay, az, t * DAY, 0, 0)
    if not ok:
        return 1e10, 1e5, 1e17
    d = abs(math.sqrt(b1 * b1 + b2 * b2 + b3 * b3) - V_START)
    dvs[0] = d
    DV = math.sqrt(d * d + eps * eps) - eps
    viol = max(-1e17, peri_violation(rx, ry, rz, b1, b2, b3, t))
    for i in range(6):
        beta = x[3 + 4 * i]; rp = x[4 + 4 * i]; eta = x[5 + 4 * i]; T = x[6 + 4 * i]
        o1, o2, o3 = flyby(e1, e2, e3, pvx, pvy, pvz, rp * R_PL, beta, MUP[k])
        tc = eta * T
        viol = max(viol, peri_violation(ax, ay, az, o1, o2, o3, tc))
        mx, my, mz, w1, w2, w3 = kepler(ax, ay, az, o1, o2, o3, tc * DAY)
        t += T
        k = seq[i + 1]
        ax, ay, az, pvx, pvy, pvz = eph(k, t)
        ok, b1, b2, b3, e1, e2, e3 = lambert(mx, my, mz, ax, ay, az, (1 - eta) * T * DAY, 0, 0)
        if not ok:
            return 1e10, 1e5, 1e17
        viol = max(viol, peri_violation(mx, my, mz, b1, b2, b3, (1 - eta) * T))
        d2 = (b1 - w1) ** 2 + (b2 - w2) ** 2 + (b3 - w3) ** 2
        dvs[i + 1] = math.sqrt(d2)
        DV += math.sqrt(d2 + eps * eps) - eps
    return DV, t, viol


@njit(**NJ)
def fitvec(x, seq, out):
    """like fitness() but returns the signed/vector impulses: out[0]=|v0|-V_START,
    out[1:19]= six DSM vectors, out[19:] = periapsis violations of the 13 arcs (always rp-based if passed)"""
    u = x[0]; v = x[1]
    th = 2 * math.pi * u
    ph = math.acos(2 * v - 1) - math.pi / 2
    rx = R_START * math.cos(ph) * math.cos(th)
    ry = R_START * math.cos(ph) * math.sin(th)
    rz = R_START * math.sin(ph)
    t = x[2]
    k = seq[0]
    ax, ay, az, pvx, pvy, pvz = eph(k, t)
    ok, b1, b2, b3, e1, e2, e3 = lambert(rx, ry, rz, ax, ay, az, t * DAY, 0, 0)
    if not ok:
        return False
    out[0] = math.sqrt(b1 * b1 + b2 * b2 + b3 * b3) - V_START
    out[19] = peri_violation(rx, ry, rz, b1, b2, b3, t)
    for i in range(6):
        beta = x[3 + 4 * i]; rp = x[4 + 4 * i]; eta = x[5 + 4 * i]; T = x[6 + 4 * i]
        o1, o2, o3 = flyby(e1, e2, e3, pvx, pvy, pvz, rp * R_PL, beta, MUP[k])
        tc = eta * T
        out[20 + 2 * i] = peri_violation(ax, ay, az, o1, o2, o3, tc)
        mx, my, mz, w1, w2, w3 = kepler(ax, ay, az, o1, o2, o3, tc * DAY)
        t += T
        k = seq[i + 1]
        ax, ay, az, pvx, pvy, pvz = eph(k, t)
        ok, b1, b2, b3, e1, e2, e3 = lambert(mx, my, mz, ax, ay, az, (1 - eta) * T * DAY, 0, 0)
        if not ok:
            return False
        out[21 + 2 * i] = peri_violation(mx, my, mz, b1, b2, b3, (1 - eta) * T)
        out[1 + 3 * i] = b1 - w1; out[2 + 3 * i] = b2 - w2; out[3 + 3 * i] = b3 - w3
    return True
