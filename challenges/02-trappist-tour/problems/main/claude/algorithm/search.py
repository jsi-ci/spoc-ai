"""
Beam search over (planet sequence, revolution numbers, encounter epochs) with
per-leg fly-by + DSM refinement, and a projected-BFGS optimiser used both for
single legs (4-6 variables) and for complete tours (27 variables).

objective used everywhere:  J = total mission time [d] + lam * total DV [m/s]
"""
import math
import numpy as np
from numba import njit
from kernel import *

NJ = dict(cache=True, fastmath=False, error_model='numpy')


# --------------------------------------------------------------- objectives
@njit(**NJ)
def pen(viol):
    """smooth-ish exact penalty (days) on the star-distance constraint (metres)"""
    p = (viol + 2e4) / 1e6
    if p <= 0:
        return 0.0
    if p < 0.1:
        return 20 * p * p / 0.2
    return 20 * (p - 0.05)


@njit(**NJ)
def leg_eval(k, t, vin, beta, rp, eta, T, k2, pos, out):
    """fly-by at planet k at time t, coast, DSM, lambert to k2. pos = eph(k,t).
    out[0:3] arrival velocity; returns dsm, violation"""
    o1, o2, o3 = flyby(vin[0], vin[1], vin[2], pos[3], pos[4], pos[5], rp * R_PL, beta, MUP[k])
    tc = eta * T
    viol = peri_violation(pos[0], pos[1], pos[2], o1, o2, o3, tc)
    mx, my, mz, w1, w2, w3 = kepler(pos[0], pos[1], pos[2], o1, o2, o3, tc * DAY)
    ax, ay, az, _, _, _ = eph(k2, t + T)
    ok, b1, b2, b3, e1, e2, e3 = lambert(mx, my, mz, ax, ay, az, (1 - eta) * T * DAY, 0, 0)
    if not ok:
        return 1e7, 1e12
    viol = max(viol, peri_violation(mx, my, mz, b1, b2, b3, (1 - eta) * T))
    out[0] = e1; out[1] = e2; out[2] = e3
    return math.sqrt((b1 - w1) ** 2 + (b2 - w2) ** 2 + (b3 - w3) ** 2), viol


@njit(**NJ)
def first_leg(k, u, v, t, out):
    th = 2 * math.pi * u
    ph = math.acos(2 * v - 1) - math.pi / 2
    rx = R_START * math.cos(ph) * math.cos(th)
    ry = R_START * math.cos(ph) * math.sin(th)
    rz = R_START * math.sin(ph)
    ax, ay, az, _, _, _ = eph(k, t)
    ok, b1, b2, b3, e1, e2, e3 = lambert(rx, ry, rz, ax, ay, az, t * DAY, 0, 0)
    if not ok:
        return 1e7, 1e12
    out[0] = e1; out[1] = e2; out[2] = e3
    return abs(math.sqrt(b1 * b1 + b2 * b2 + b3 * b3) - V_START), peri_violation(rx, ry, rz, b1, b2, b3, t)


# context for the optimiser: mode, lam, eps, ints, floats
@njit(**NJ)
def objective(mode, z, scale, lam, eps, ic, fc, work):
    """mode 0: first leg pair  z = u,v,beta,lnrp,eta,T  (t1 fixed in fc[0])
       mode 1: single leg      z = beta,lnrp,eta,T
       mode 2: full tour       z = 27 variables (rp in log)
       mode 3: full tour with weights wD=lam, wT=fc[0]"""
    if mode == 1:
        d, viol = leg_eval(ic[0], fc[0], fc[1:4], z[0] * scale[0], math.exp(z[1] * scale[1]), z[2] * scale[2],
                           z[3] * scale[3], ic[1], fc[4:10], work)
        return z[3] * scale[3] + lam * (math.sqrt(d * d + eps * eps) - eps) + pen(viol)
    if mode == 0:
        d0, vi0 = first_leg(ic[0], z[0] * scale[0], z[1] * scale[1], fc[0], work)
        if d0 > 1e6:
            return 1e9
        vin = work[0:3].copy()
        d, viol = leg_eval(ic[0], fc[0], vin, z[2] * scale[2], math.exp(z[3] * scale[3]), z[4] * scale[4],
                           z[5] * scale[5], ic[1], fc[4:10], work)
        return (z[5] * scale[5] + lam * (math.sqrt(d * d + eps * eps) - eps + math.sqrt(d0 * d0 + eps * eps) - eps)
                + pen(viol) + pen(vi0))
    x = work[10:37]
    for i in range(27):
        x[i] = z[i] * scale[i]
    for i in range(6):
        x[4 + 4 * i] = math.exp(x[4 + 4 * i])
    D, T, viol = fitness(x, ic, eps, work[0:7])
    if mode == 2:
        return T + lam * D + pen(viol)
    return fc[0] * T + lam * D + pen(viol)


@njit(**NJ)
def pbfgs(mode, z, lo, hi, scale, lam, eps, ic, fc, work, itmax, h, central, ftol):
    """projected BFGS with numerical gradients. z is modified in place; returns f"""
    n = len(z)
    f = objective(mode, z, scale, lam, eps, ic, fc, work)
    H = np.eye(n)
    g = np.zeros(n); gn = np.zeros(n); d = np.zeros(n); zn = z.copy(); Hy = np.zeros(n)
    s = np.zeros(n); y = np.zeros(n)
    act = np.zeros(n, np.bool_)

    def_first = True
    small = 0
    for i in range(n):
        zi = z[i]
        hh = h if zi + h <= hi[i] else -h
        z[i] = zi + hh
        f1 = objective(mode, z, scale, lam, eps, ic, fc, work)
        if central and lo[i] <= zi - hh <= hi[i]:
            z[i] = zi - hh
            f2 = objective(mode, z, scale, lam, eps, ic, fc, work)
            g[i] = (f1 - f2) / (2 * hh)
        else:
            g[i] = (f1 - f) / hh
        z[i] = zi
    for it in range(itmax):
        changed = False
        for i in range(n):
            a = (z[i] <= lo[i] + 1e-12 and g[i] > 0) or (z[i] >= hi[i] - 1e-12 and g[i] < 0)
            if a != act[i]:
                changed = True
            act[i] = a
        gm = 0.0
        for i in range(n):
            if not act[i]:
                gm = max(gm, abs(g[i]))
        if gm < 1e-9:
            break
        slope = 0.0
        for i in range(n):
            if act[i]:
                d[i] = 0.0
                continue
            q = 0.0
            for j in range(n):
                if not act[j]:
                    q -= H[i, j] * g[j]
            d[i] = q
        for i in range(n):
            slope += d[i] * g[i]
        if not (slope < 0):
            for i in range(n):
                for j in range(n):
                    H[i, j] = 1.0 if i == j else 0.0
                d[i] = 0.0 if act[i] else -g[i]
            slope = 0.0
            for i in range(n):
                slope += d[i] * g[i]
            def_first = True
            if slope == 0: break
        if def_first:
            sc = 0.3 / max(gm, 1e-30)
            if sc < 1.0 or True:
                for i in range(n):
                    d[i] *= min(sc, 1e6)
                slope *= min(sc, 1e6)
        mx = 0.0
        for i in range(n):
            mx = max(mx, abs(d[i]))
        al = 1.0 if mx < 5.0 else 5.0 / mx
        ok = False
        for ls in range(22):
            for i in range(n):
                zn[i] = min(hi[i], max(lo[i], z[i] + al * d[i]))
            fn = objective(mode, zn, scale, lam, eps, ic, fc, work)
            if fn < f + 1e-4 * al * slope:
                ok = True
                break
            # quadratic interpolation
            den = 2 * (fn - f - al * slope)
            a2 = -slope * al * al / den if den > 0 else 0.3 * al
            al = min(0.5 * al, max(0.08 * al, a2))
        if not ok:
            if def_first:
                break
            for i in range(n):
                for j in range(n):
                    H[i, j] = 1.0 if i == j else 0.0
            def_first = True
            continue
        for i in range(n):
            zi = zn[i]
            hh = h if zi + h <= hi[i] else -h
            zn[i] = zi + hh
            f1 = objective(mode, zn, scale, lam, eps, ic, fc, work)
            if central and lo[i] <= zi - hh <= hi[i]:
                zn[i] = zi - hh
                f2 = objective(mode, zn, scale, lam, eps, ic, fc, work)
                gn[i] = (f1 - f2) / (2 * hh)
            else:
                gn[i] = (f1 - fn) / hh
            zn[i] = zi
        sy = 0.0; yy = 0.0; ss = 0.0
        for i in range(n):
            s[i] = zn[i] - z[i]
            y[i] = gn[i] - g[i]
            sy += s[i] * y[i]; yy += y[i] * y[i]; ss += s[i] * s[i]
        if sy > 1e-10 * math.sqrt(yy * ss):
            if def_first:
                for i in range(n):
                    for j in range(n):
                        H[i, j] = sy / yy if i == j else 0.0
                def_first = False
            yHy = 0.0
            for i in range(n):
                q = 0.0
                for j in range(n):
                    q += H[i, j] * y[j]
                Hy[i] = q
                yHy += q * y[i]
            c = (1 + yHy / sy) / sy
            for i in range(n):
                for j in range(n):
                    H[i, j] += c * s[i] * s[j] - (Hy[i] * s[j] + s[i] * Hy[j]) / sy
        df = f - fn
        f = fn
        for i in range(n):
            z[i] = zn[i]; g[i] = gn[i]
        if df < ftol:
            small += 1
            if small >= 3:
                break
        else:
            small = 0
    return f


SC1 = np.array([0.05, 0.05, 0.03, 0.05])
SC0 = np.array([2e-3, 2e-3, 0.05, 0.05, 0.03, 0.05])
SCF = np.array([2e-3, 2e-3, 0.05] + [0.05, 0.05, 0.03, 0.05] * 6)
LRP0 = math.log(1.1); LRP1 = math.log(100.0)


@njit(**NJ)
def full_opt(x, seq, lam, wT, eps, itmax, h, central, ftol, sscale):
    """optimise all 27 variables for wT*T + lam*DV. x modified in place. returns f"""
    z = np.zeros(27); lo = np.zeros(27); hi = np.zeros(27)
    sc = SCF * sscale
    for i in range(27):
        z[i] = x[i]
    lo[0] = -10; hi[0] = 10; lo[1] = 0.25; hi[1] = 0.75; lo[2] = 5.0; hi[2] = 2000.
    for i in range(6):
        z[4 + 4 * i] = math.log(x[4 + 4 * i])
        lo[3 + 4 * i] = -100; hi[3 + 4 * i] = 100
        lo[4 + 4 * i] = LRP0; hi[4 + 4 * i] = LRP1
        lo[5 + 4 * i] = 1e-3; hi[5 + 4 * i] = 1 - 1e-3
        lo[6 + 4 * i] = 5.0; hi[6 + 4 * i] = 2000.
    for i in range(27):
        z[i] = z[i] / sc[i]; lo[i] = lo[i] / sc[i]; hi[i] = hi[i] / sc[i]
    work = np.zeros(40)
    fc = np.zeros(10); fc[0] = wT
    f = pbfgs(3, z, lo, hi, sc, lam, eps, seq, fc, work, itmax, h, central, ftol)
    for i in range(27):
        x[i] = min(hi[i], max(lo[i], z[i])) * sc[i]
    for i in range(6):
        x[4 + 4 * i] = min(100.0, max(1.1, math.exp(x[4 + 4 * i])))
        x[6 + 4 * i] = max(5.0, x[6 + 4 * i])
        x[3 + 4 * i] = x[3 + 4 * i] % (2 * math.pi)
    x[0] = x[0] % 1.0
    return f


# --------------------------------------------------------------- leg refinement
@njit(**NJ)
def flyby_params(vin, pos, o1, o2, o3, mup):
    """beta, rp (planet radii) of the feasible fly-by closest to the requested outgoing velocity"""
    wx = vin[0] - pos[3]; wy = vin[1] - pos[4]; wz = vin[2] - pos[5]
    w2 = wx * wx + wy * wy + wz * wz; w = math.sqrt(w2)
    ix = wx / w; iy = wy / w; iz = wz / w
    px = pos[3]; py = pos[4]; pz = pos[5]
    jx = iy * pz - iz * py; jy = iz * px - ix * pz; jz = ix * py - iy * px
    jn = math.sqrt(jx * jx + jy * jy + jz * jz)
    jx /= jn; jy /= jn; jz /= jn
    kx = iy * jz - iz * jy; ky = iz * jx - ix * jz; kz = ix * jy - iy * jx
    qx = o1 - px; qy = o2 - py; qz = o3 - pz
    q = math.sqrt(qx * qx + qy * qy + qz * qz)
    ci = (qx * ix + qy * iy + qz * iz) / q
    beta = math.atan2(qx * kx + qy * ky + qz * kz, qx * jx + qy * jy + qz * jz)
    if beta < 0: beta += 2 * math.pi
    delta = math.acos(min(1.0, max(-1.0, ci)))
    sd = math.sin(delta / 2)
    rp = 100.0 if sd < 1e-9 else mup / w2 * (1 / sd - 1) / R_PL
    return beta, min(100.0, max(1.1, rp))


ETAS = np.array([0.004, 0.015, 0.03, 0.06, 0.1, 0.17, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.83, 0.9, 0.95])


@njit(**NJ)
def refine_leg(k, t, vin, pos, k2, T, o1, o2, o3, lam, itmax, zout, work):
    """1-DSM leg optimisation from a (multi-rev) ballistic guess. zout=[beta,rp,eta,T,dsm,vx,vy,vz]"""
    beta, rp = flyby_params(vin, pos, o1, o2, o3, MUP[k])
    b1 = 1e18; b2 = 1e18; e1 = 0.5; e2 = 0.5
    for e in ETAS:
        d, vi = leg_eval(k, t, vin, beta, rp, e, T, k2, pos, work)
        c = d + 1 / lam * pen(vi)
        if c < b1:
            b2 = b1; e2 = e1; b1 = c; e1 = e
        elif c < b2:
            b2 = c; e2 = e
    if b1 > 6000:
        return 1e9
    ic = np.array([k, k2]); fc = np.zeros(10)
    fc[0] = t
    fc[1:4] = vin; fc[4:10] = pos
    lo = np.array([-100., LRP0, 1e-3, 5.0]) / SC1
    hi = np.array([100., LRP1, 1 - 1e-3, 400.]) / SC1
    best = 1e18
    z = np.zeros(4)
    for tr in range(2):
        e = e1 if tr == 0 else e2
        if tr == 1 and (b1 < 60 or b2 > 6000):
            break
        z[0] = beta / SC1[0]; z[1] = math.log(rp) / SC1[1]; z[2] = e / SC1[2]; z[3] = T / SC1[3]
        f = pbfgs(1, z, lo, hi, SC1, lam, 2.0, ic, fc, work, itmax, 1e-5, False, 1e-3)
        if f < best:
            best = f
            zout[0] = z[0] * SC1[0]; zout[1] = min(100., max(1.1, math.exp(z[1] * SC1[1]))); zout[2] = z[2] * SC1[2]
            zout[3] = max(5.0, z[3] * SC1[3])
    d, vi = leg_eval(k, t, vin, zout[0], zout[1], zout[2], zout[3], k2, pos, work)
    if vi > 0:
        return 1e9
    zout[4] = d; zout[5:8] = work[0:3]
    return zout[3] + lam * d


# --------------------------------------------------------------- expansions
@njit(**NJ)
def mismatch(Vin, ix, iy, iz, dmax, cdm, wx, wy, wz):
    """distance between requested v_inf_out and the feasible set (sphere cap)"""
    w = math.sqrt(wx * wx + wy * wy + wz * wz)
    c = (wx * ix + wy * iy + wz * iz) / w
    if c >= cdm:
        return abs(w - Vin)
    th = math.acos(max(-1.0, c)) - dmax
    return math.sqrt(max(0., w * w + Vin * Vin - 2 * w * Vin * math.cos(th)))


@njit(**NJ)
def expand(k, t, vin, mask, lam, Tmax, thr, mper, maxc, cand, NS):
    """scan ballistic (multi-rev) transfers from state to all unvisited planets.
    cand rows: [score, k2, T, m, o1,o2,o3]. returns number"""
    pos = eph(k, t)
    wx = vin[0] - pos[3]; wy = vin[1] - pos[4]; wz = vin[2] - pos[5]
    V = math.sqrt(wx * wx + wy * wy + wz * wz)
    ix = wx / V; iy = wy / V; iz = wz / V
    dmax = 2 * math.asin(1 / (1 + 1.1 * R_PL * V * V / MUP[k])); cdm = math.cos(dmax)
    vp = math.sqrt(pos[3] ** 2 + pos[4] ** 2 + pos[5] ** 2)
    r = math.sqrt(pos[0] ** 2 + pos[1] ** 2 + pos[2] ** 2)
    ca = (ix * pos[3] + iy * pos[4] + iz * pos[5]) / vp
    ain = math.acos(min(1., max(-1., ca)))
    a0 = max(0., ain - dmax); a1 = min(math.pi, ain + dmax)
    s2max = vp * vp + V * V + 2 * vp * V * math.cos(a0)
    s2min = vp * vp + V * V + 2 * vp * V * math.cos(a1)
    # margin for DSMs
    s2max = (math.sqrt(s2max) + thr) ** 2; s2min = max(1., (math.sqrt(s2min) - thr)) ** 2
    emax = s2max / 2 - MU / r; emin = s2min / 2 - MU / r
    Pmin = 2 * math.pi * MU / (2 * abs(min(emin, -1e6))) ** 1.5 / DAY
    Pmax = 1e9 if emax >= -1e6 else 2 * math.pi * MU / (2 * abs(emax)) ** 1.5 / DAY
    nc = 0
    for k2 in range(7):
        if (mask >> k2) & 1:
            continue
        st = PER[k2] / NS
        n = int((Tmax - 5.0) / st) + 1
        Nhi = int(math.ceil(Tmax / Pmin))
        for N in range(0, Nhi + 1):
            if N > 0 and N * Pmin > Tmax:
                break
            for br in range(0, 1 if N == 0 else 2):
                m1 = 1e18; m2 = 1e18      # previous, one before
                lo1 = 0.; lo2 = 0.; lo3 = 0.
                i0 = max(0, int(((N - 1) * Pmin - 5.0) / st) - 1)
                i1 = n if Pmax > 1e8 else min(n, int(((N + 1.5) * Pmax - 5.0) / st) + 2)
                for i in range(i0, i1):
                    T = 5.0 + i * st
                    ax, ay, az, _, _, _ = eph(k2, t + T)
                    ok, o1, o2, o3, _, _, _ = lambert(pos[0], pos[1], pos[2], ax, ay, az, T * DAY, N, br)
                    if ok:
                        m = mismatch(V, ix, iy, iz, dmax, cdm, o1 - pos[3], o2 - pos[4], o3 - pos[5])
                    else:
                        m = 1e18
                    if m1 < m and m1 <= m2 and m1 < 2500:
                        # refine the minimum on [T-2st, T]
                        a = max(5.0, T - 2 * st); b = T
                        Tb = T - st; mb = m1
                        for _ in range(9):
                            if Tb - a > b - Tb:
                                Tq = Tb - 0.4 * (Tb - a)
                            else:
                                Tq = Tb + 0.4 * (b - Tb)
                            ax, ay, az, _, _, _ = eph(k2, t + Tq)
                            okq, q1, q2, q3, _, _, _ = lambert(pos[0], pos[1], pos[2], ax, ay, az, Tq * DAY, N, br)
                            mq = mismatch(V, ix, iy, iz, dmax, cdm, q1 - pos[3], q2 - pos[4], q3 - pos[5]) if okq else 1e18
                            if mq < mb:
                                if Tq > Tb: a = Tb
                                else: b = Tb
                                Tb = Tq; mb = mq; lo1 = q1; lo2 = q2; lo3 = q3
                            else:
                                if Tq > Tb: b = Tq
                                else: a = Tq
                        if mb < thr and nc < maxc:
                            cand[nc, 0] = Tb + lam * mb; cand[nc, 1] = k2; cand[nc, 2] = Tb; cand[nc, 3] = mb
                            cand[nc, 4] = lo1; cand[nc, 5] = lo2; cand[nc, 6] = lo3
                            nc += 1
                    m2 = m1; m1 = m
                    lo1 = o1; lo2 = o2; lo3 = o3
    return nc


@njit(**NJ)
def expand_level(X, S, tt, DD, VV, masks, depth, lam, Tmax, thr, mper, NS, itmax, jcut, OX, OS, Ot, OD, OV, OM, OJ, OP):
    """expand all beam states (depth = number of visited planets). fills O* arrays; returns count"""
    nb = len(tt); cap = len(Ot); no = 0
    cand = np.zeros((3000, 7)); z = np.zeros(8); work = np.zeros(40)
    pos = np.zeros(6)
    cnt = np.zeros(7, np.int64)
    for b in range(nb):
        k = S[b, depth - 1]
        tm = min(Tmax, jcut - tt[b] - lam * DD[b])
        if tm < 5.5:
            continue
        nc = expand(k, tt[b], VV[b], masks[b], lam, tm, thr, mper, 3000, cand, NS)
        if nc == 0:
            continue
        p = eph(k, tt[b])
        for i in range(6): pos[i] = p[i]
        idx = np.argsort(cand[:nc, 0])
        cnt[:] = 0
        for q in range(nc):
            c = cand[idx[q]]
            k2 = int(c[1])
            if cnt[k2] >= mper:
                continue
            cnt[k2] += 1
            f = refine_leg(k, tt[b], VV[b], pos, k2, c[2], c[4], c[5], c[6], lam, itmax, z, work)
            if f > 1e8 or no >= cap:
                continue
            J = tt[b] + lam * DD[b] + f
            if J > jcut:
                continue
            OX[no] = X[b]; OS[no] = S[b]
            j = 3 + 4 * (depth - 1)
            OX[no, j] = z[0] % (2 * math.pi); OX[no, j + 1] = z[1]; OX[no, j + 2] = z[2]; OX[no, j + 3] = z[3]
            OS[no, depth] = k2
            Ot[no] = tt[b] + z[3]; OD[no] = DD[b] + z[4]
            OV[no] = z[5:8]; OM[no] = masks[b] | (1 << k2); OJ[no] = J; OP[no] = b
            no += 1
    return no


# --------------------------------------------------------------- first two encounters
@njit(**NJ)
def tperi(r, q):
    """parabolic time (days) between radius r and periapsis q"""
    if r <= q: return 0.0
    return math.sqrt(2 / MU) * (r + 2 * q) / 3 * math.sqrt(r - q) / DAY


@njit(**NJ)
def e_of_t(tp, tab):
    """signed speed excess [m/s] whose periapsis passage is at tp"""
    n = tab.shape[0]
    if tp >= tab[0, 1]: return tab[0, 0] + (tp - tab[0, 1]) / (tab[1, 1] - tab[0, 1]) * (tab[1, 0] - tab[0, 0])
    for i in range(1, n):
        if tp >= tab[i, 1]:
            return tab[i - 1, 0] + (tp - tab[i - 1, 1]) / (tab[i, 1] - tab[i - 1, 1]) * (tab[i, 0] - tab[i - 1, 0])
    return tab[n - 1, 0] + (tp - tab[n - 1, 1]) / (tab[n - 1, 1] - tab[n - 2, 1]) * (tab[n - 1, 0] - tab[n - 2, 0])


@njit(**NJ)
def first_scan(ta, tb, n1, lam, Tmax, thr, NS, etab, cand, p1only, p2only=-1):
    """enumerate (p1,t1) x (p2,t2) x N. cand rows:
    [score, p1, p2, t1, T, m, v_in(3), v_out(3)]"""
    nc = 0; cap = cand.shape[0]
    E1 = 0.0
    for k in range(7):
        if p1only >= 0 and k != p1only: continue
        for it in range(n1):
            t1 = ta + (tb - ta) * (it + 0.5) / n1
            p = eph(k, t1)
            r = math.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
            vp = math.sqrt(p[3] ** 2 + p[4] ** 2 + p[5] ** 2)
            e0 = e_of_t(t1, etab)
            for k2 in range(7):
                if k2 == k or (p2only >= 0 and k2 != p2only): continue
                st = PER[k2] / NS
                n = int((Tmax - 5.0) / st) + 1
                for mode in range(3):
                    N = 0 if mode == 0 else 1
                    br = 1 if mode == 2 else 0
                    s1 = 1e18; s2 = 1e18
                    row = np.zeros(12); rowp = np.zeros(12)
                    for i in range(n):
                        T = 5.0 + i * st
                        ax, ay, az, _, _, _ = eph(k2, t1 + T)
                        ok, o1, o2, o3, _, _, _ = lambert(p[0], p[1], p[2], ax, ay, az, T * DAY, N, br)
                        sc = 1e18
                        if ok:
                            wx = o1 - p[3]; wy = o2 - p[4]; wz = o3 - p[5]
                            V2 = wx * wx + wy * wy + wz * wz; V = math.sqrt(V2)
                            so2 = o1 * o1 + o2 * o2 + o3 * o3
                            # incoming speed at r from energy
                            vs2 = (V_START + e0) ** 2 + 2 * MU * (1 / r - 1 / R_START)
                            co = (so2 - vp * vp - V2) / (2 * vp * V)         # cos alpha_out
                            ci = (vs2 - vp * vp - V2) / (2 * vp * V)         # cos alpha_in with same v_inf
                            if V < 80e3 and co > -1 and so2 < 2 * MU / r:
                                m = 0.0
                                if ci > 1 or ci < -1:
                                    # v_inf too small/large: pay the gap
                                    Vn = abs(math.sqrt(vs2) - vp)
                                    m = abs(Vn - V); ci = 1.0 if ci > 1 else -1.0
                                    Vi = Vn
                                else:
                                    Vi = V
                                ao = math.acos(min(1., max(-1., co))); ai = math.acos(ci)
                                dm = 2 * math.asin(1 / (1 + 1.1 * R_PL * V2 / MUP[k]))
                                tu = abs(ao - ai)
                                if tu > dm:
                                    gap = 2 * V * math.sin((tu - dm) / 2)
                                    m = math.sqrt(m * m + gap * gap)
                                if m < thr:
                                    # build v_in: azimuth of v_out about vp
                                    ux = p[3] / vp; uy = p[4] / vp; uz = p[5] / vp
                                    c = wx * ux + wy * uy + wz * uz
                                    tx = wx - c * ux; ty = wy - c * uy; tz = wz - c * uz
                                    tn = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-9
                                    si = math.sqrt(max(0., 1 - ci * ci))
                                    vx = p[3] + Vi * (ci * ux + si * tx / tn)
                                    vy = p[4] + Vi * (ci * uy + si * ty / tn)
                                    vz = p[5] + Vi * (ci * uz + si * tz / tn)
                                    hx = p[1] * vz - p[2] * vy; hy = p[2] * vx - p[0] * vz; hz = p[0] * vy - p[1] * vx
                                    h2 = hx * hx + hy * hy + hz * hz
                                    q = h2 / MU / 2
                                    rv = p[0] * vx + p[1] * vy + p[2] * vz
                                    # outgoing orbit periapsis
                                    gx = p[1] * o3 - p[2] * o2; gy = p[2] * o1 - p[0] * o3; gz = p[0] * o2 - p[1] * o1
                                    pp = (gx * gx + gy * gy + gz * gz) / MU
                                    al = 2 / r - so2 / MU
                                    ec = math.sqrt(max(0., 1 - pp * al))
                                    qo = pp / (1 + ec)
                                    if hz > 0 and (rv < 0 or q > 0.97 * R_SAFE) and qo > 0.97 * R_SAFE:
                                        tq = tperi(r, q)
                                        e = abs(e_of_t(t1 + tq if rv < 0 else t1 - tq, etab))
                                        sc = t1 + T + lam * (m + e)
                                        row[0] = sc; row[1] = k; row[2] = k2; row[3] = t1; row[4] = T; row[5] = m
                                        row[6] = vx; row[7] = vy; row[8] = vz; row[9] = o1; row[10] = o2; row[11] = o3
                        if s1 < 1e17 and s1 <= sc and s1 <= s2 and nc < cap:
                            cand[nc] = rowp; nc += 1
                        s2 = s1; s1 = sc
                        rowp[:] = row
    return nc


@njit(**NJ)
def first_refine(cand, lam, itmax, OX, OS, Ot, OD, OV, OM, OJ):
    no = 0
    work = np.zeros(40); z = np.zeros(6); vin = np.zeros(3); pos = np.zeros(6); fc = np.zeros(10)
    lo = np.array([-10., 0.25, -100., LRP0, 1e-3, 5.0]) / SC0
    hi = np.array([10., 0.75, 100., LRP1, 1 - 1e-3, 400.]) / SC0
    for q in range(len(cand)):
        c = cand[q]
        k = int(c[1]); k2 = int(c[2]); t1 = c[3]; T = c[4]
        p = eph(k, t1)
        for i in range(6): pos[i] = p[i]
        sx, sy, sz, _, _, _ = kepler(p[0], p[1], p[2], c[6], c[7], c[8], -t1 * DAY)
        R = math.sqrt(sx * sx + sy * sy + sz * sz)
        u = math.atan2(sy, sx) / (2 * math.pi) % 1.0
        v = 0.5 * (1 + min(0.5, max(-0.5, sz / R)))      # sin(lat)=2v-1
        d0, vi0 = first_leg(k, u, v, t1, work)
        if d0 > 1e6: continue
        vin[:] = work[0:3]
        beta, rp = flyby_params(vin, pos, c[9], c[10], c[11], MUP[k])
        b1 = 1e18; e1 = 0.5
        for e in ETAS:
            d, vi = leg_eval(k, t1, vin, beta, rp, e, T, k2, pos, work)
            cc = d + pen(vi) / lam
            if cc < b1: b1 = cc; e1 = e
        ic = np.array([k, k2])
        fc[0] = t1; fc[4:10] = pos
        z[0] = u / SC0[0]; z[1] = v / SC0[1]; z[2] = beta / SC0[2]; z[3] = math.log(rp) / SC0[3]
        z[4] = e1 / SC0[4]; z[5] = T / SC0[5]
        f = pbfgs(0, z, lo, hi, SC0, lam, 2.0, ic, fc, work, itmax, 1e-5, False, 1e-3)
        u = z[0] * SC0[0]; v = min(0.75, max(0.25, z[1] * SC0[1]))
        d0, vi0 = first_leg(k, u, v, t1, work)
        if d0 > 1e5 or vi0 > 0: continue
        vin[:] = work[0:3]
        rp = min(100., max(1.1, math.exp(z[3] * SC0[3]))); T = max(5., z[5] * SC0[5])
        d, vi = leg_eval(k, t1, vin, z[2] * SC0[2], rp, z[4] * SC0[4], T, k2, pos, work)
        if vi > 0 or d > 5e3: continue
        OX[no, 0] = u % 1.0; OX[no, 1] = v; OX[no, 2] = t1
        OX[no, 3] = (z[2] * SC0[2]) % (2 * math.pi); OX[no, 4] = rp; OX[no, 5] = z[4] * SC0[4]; OX[no, 6] = T
        OS[no, 0] = k; OS[no, 1] = k2
        Ot[no] = t1 + T; OD[no] = d0 + d; OV[no] = work[0:3]
        OM[no] = (1 << k) | (1 << k2)
        OJ[no] = t1 + T + lam * (d0 + d)
        no += 1
    return no
