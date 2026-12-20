"""Compiled Levenberg-Marquardt / IRLS optimiser for (partial) tours.
 min  wT*T + lam*sum_i |dv_i(x)| + penalty      (x: 3+4(m-1) variables, m visited planets)
The impulses are linearised as vectors, the norms are kept exact in the model, so the method
follows the ballistic manifold (dv_i = 0) without stalling on the kink."""
from search import *

@njit(**NJ)
def pvec(z, sc, seq, m, out, vend):
    """out[0]=signed v0 excess, out[1:3m-2]=DSM vectors; returns T, violation"""
    u = z[0] * sc[0]; v = z[1] * sc[1]; t = z[2] * sc[2]
    if not (0 <= v <= 1): return 1e6, 1e17
    th = 2 * math.pi * u
    ph = math.acos(2 * v - 1) - math.pi / 2
    rx = R_START * math.cos(ph) * math.cos(th); ry = R_START * math.cos(ph) * math.sin(th); rz = R_START * math.sin(ph)
    k = seq[0]
    ax, ay, az, pvx, pvy, pvz = eph(k, t)
    ok, b1, b2, b3, e1, e2, e3 = lambert(rx, ry, rz, ax, ay, az, t * DAY, 0, 0)
    if not ok: return 1e6, 1e17
    out[0] = math.sqrt(b1 * b1 + b2 * b2 + b3 * b3) - V_START
    viol = peri_violation(rx, ry, rz, b1, b2, b3, t)
    for i in range(m - 1):
        j = 3 + 4 * i
        beta = z[j] * sc[j]; rp = math.exp(z[j + 1] * sc[j + 1]); eta = z[j + 2] * sc[j + 2]; T = z[j + 3] * sc[j + 3]
        o1, o2, o3 = flyby(e1, e2, e3, pvx, pvy, pvz, rp * R_PL, beta, MUP[k])
        tc = eta * T
        viol = max(viol, peri_violation(ax, ay, az, o1, o2, o3, tc))
        mx, my, mz, w1, w2, w3 = kepler(ax, ay, az, o1, o2, o3, tc * DAY)
        t += T
        k = seq[i + 1]
        ax, ay, az, pvx, pvy, pvz = eph(k, t)
        ok, b1, b2, b3, e1, e2, e3 = lambert(mx, my, mz, ax, ay, az, (1 - eta) * T * DAY, 0, 0)
        if not ok: return 1e6, 1e17
        viol = max(viol, peri_violation(mx, my, mz, b1, b2, b3, (1 - eta) * T))
        out[1 + 3 * i] = b1 - w1; out[2 + 3 * i] = b2 - w2; out[3 + 3 * i] = b3 - w3
    vend[0] = e1; vend[1] = e2; vend[2] = e3
    # arrival energy (km^2/s^2)
    r = math.sqrt(ax * ax + ay * ay + az * az)
    vend[3] = ((e1 * e1 + e2 * e2 + e3 * e3) / 2 - MU / r) / 1e6
    return t, viol


@njit(**NJ)
def nrm(o, m, eps):
    f = math.sqrt(o[0] * o[0] + eps * eps) - eps
    for i in range(m - 1):
        f += math.sqrt(o[1 + 3 * i] ** 2 + o[2 + 3 * i] ** 2 + o[3 + 3 * i] ** 2 + eps * eps) - eps
    return f


@njit(**NJ)
def chol_solve(A, b, n):
    """in-place Cholesky solve"""
    for j in range(n):
        s = A[j, j]
        for k in range(j): s -= A[j, k] * A[j, k]
        if s <= 0: return False
        d = math.sqrt(s); A[j, j] = d
        for i in range(j + 1, n):
            s = A[i, j]
            for k in range(j): s -= A[i, k] * A[j, k]
            A[i, j] = s / d
    for i in range(n):
        s = b[i]
        for k in range(i): s -= A[i, k] * b[k]
        b[i] = s / A[i, i]
    for i in range(n - 1, -1, -1):
        s = b[i]
        for k in range(i + 1, n): s -= A[k, i] * b[k]
        b[i] = s / A[i, i]
    return True


@njit(**NJ)
def lm_opt(x, seq, m, lam, wT, wE, itmax, eps, ftol):
    """optimise the first m encounters of the tour in place. returns merit, T, D, viol ; vend = arrival v"""
    n = 3 + 4 * (m - 1); nr = 1 + 3 * (m - 1)
    sc = SCF[:n].copy()
    z = np.zeros(n); lo = np.zeros(n); hi = np.zeros(n)
    for i in range(n): z[i] = x[i]
    lo[0] = -10; hi[0] = 10; lo[1] = 0.25; hi[1] = 0.75; lo[2] = 5.; hi[2] = 2000.
    for i in range(m - 1):
        j = 3 + 4 * i
        z[j + 1] = math.log(x[j + 1])
        lo[j] = -100; hi[j] = 100; lo[j + 1] = LRP0; hi[j + 1] = LRP1
        lo[j + 2] = 1e-3; hi[j + 2] = 1 - 1e-3; lo[j + 3] = 5.0; hi[j + 3] = 2000.
    for i in range(n):
        z[i] /= sc[i]; lo[i] /= sc[i]; hi[i] /= sc[i]
        z[i] = min(hi[i], max(lo[i], z[i]))
    o = np.zeros(19); o1 = np.zeros(19); o2 = np.zeros(19); ve = np.zeros(4); ve1 = np.zeros(4); ve2 = np.zeros(4)
    J = np.zeros((nr, n)); g = np.zeros(n); A = np.zeros((n, n)); b = np.zeros(n); s = np.zeros(n)
    W = np.zeros(nr); lin = np.zeros(nr); fixed = np.zeros(n, np.bool_); zn = np.zeros(n)
    Bq = np.zeros((n, n)); nu = np.zeros(nr); Jo = np.zeros((nr, n)); go = np.zeros(n); y = np.zeros(n); st = np.zeros(n); Bs = np.zeros(n)
    have = False
    T, vi = pvec(z, sc, seq, m, o, ve)
    f = wT * T + lam * nrm(o, m, eps) + pen(vi) + wE * ve[3]
    mu = 0.3; h = 1e-5; small = 0
    for it in range(itmax):
        for i in range(n):
            zi = z[i]
            a = min(hi[i], zi + h); c = max(lo[i], zi - h)
            z[i] = a; T1, v1 = pvec(z, sc, seq, m, o1, ve1)
            z[i] = c; T2, v2 = pvec(z, sc, seq, m, o2, ve2)
            z[i] = zi
            w = a - c
            g[i] = (wT * (T1 - T2) + pen(v1) - pen(v2) + wE * (ve1[3] - ve2[3])) / w
            for r in range(nr): J[r, i] = (o1[r] - o2[r]) / w
        if have:
            # damped BFGS update of the Lagrangian curvature
            sy = 0.; sBs = 0.; ss = 0.
            for i in range(n):
                t = g[i] - go[i]
                for r in range(nr): t += (J[r, i] - Jo[r, i]) * nu[r]
                y[i] = t
            for i in range(n):
                t = 0.
                for j in range(n): t += Bq[i, j] * st[j]
                Bs[i] = t; sBs += t * st[i]; sy += y[i] * st[i]; ss += st[i] * st[i]
            if ss > 1e-14:
                if sBs <= 1e-12 * ss:
                    if sy > 0:
                        for i in range(n): Bq[i, i] += sy / ss
                else:
                    th = 1.0 if sy >= 0.2 * sBs else 0.8 * sBs / (sBs - sy)
                    for i in range(n): y[i] = th * y[i] + (1 - th) * Bs[i]
                    sy = th * sy + (1 - th) * sBs
                    for i in range(n):
                        for j in range(n): Bq[i, j] += y[i] * y[j] / sy - Bs[i] * Bs[j] / sBs
        done = False
        for tr in range(12):
            for i in range(n):
                fixed[i] = False; s[i] = 0.0
            for q in range(7):
                # weights from current linear residual
                for r in range(nr):
                    t = o[r]
                    for i in range(n): t += J[r, i] * s[i]
                    lin[r] = t
                W[0] = lam / math.sqrt(lin[0] ** 2 + eps * eps)
                for k in range(m - 1):
                    a = 1 + 3 * k
                    w = lam / math.sqrt(lin[a] ** 2 + lin[a + 1] ** 2 + lin[a + 2] ** 2 + eps * eps)
                    W[a] = w; W[a + 1] = w; W[a + 2] = w
                for i in range(n):
                    if fixed[i]: 
                        for j in range(n): A[i, j] = 0.; A[j, i] = 0.
                    
                # rhs includes the contribution of fixed variables
                for i in range(n):
                    if fixed[i]:
                        A[i, i] = 1.0; b[i] = s[i]; continue
                    t = -g[i]
                    for j in range(n):
                        if fixed[j]: t -= Bq[i, j] * s[j]
                    for r in range(nr):
                        c = o[r]
                        for j in range(n):
                            if fixed[j]: c += J[r, j] * s[j]
                        t -= W[r] * J[r, i] * c
                    b[i] = t
                    for j in range(i + 1):
                        if fixed[j]:
                            A[i, j] = 0.; A[j, i] = 0.; continue
                        t = Bq[i, j]
                        for r in range(nr): t += W[r] * J[r, i] * J[r, j]
                        if i == j: t += mu
                        A[i, j] = t; A[j, i] = t
                if not chol_solve(A, b, n): break
                nf = 0
                for i in range(n):
                    if not fixed[i]: s[i] = b[i]
                    if not fixed[i] and (z[i] + s[i] < lo[i] or z[i] + s[i] > hi[i]):
                        s[i] = (lo[i] if z[i] + s[i] < lo[i] else hi[i]) - z[i]
                        fixed[i] = True; nf += 1
            for i in range(n): zn[i] = min(hi[i], max(lo[i], z[i] + s[i]))
            Tn, vn = pvec(zn, sc, seq, m, o1, ve1)
            fn = wT * Tn + lam * nrm(o1, m, eps) + pen(vn) + wE * ve1[3]
            # model reduction
            for r in range(nr):
                t = o[r]
                for i in range(n): t += J[r, i] * (zn[i] - z[i])
                lin[r] = t
            gs = 0.0
            for i in range(n): gs += g[i] * (zn[i] - z[i])
            for i in range(n):
                for j in range(n): gs += 0.5 * Bq[i, j] * (zn[i] - z[i]) * (zn[j] - z[j])
            pred = lam * nrm(o, m, eps) - lam * nrm(lin, m, eps) - gs
            act = f - fn
            if act > 0.1 * pred and act > 0:
                if act > 0.7 * pred: mu = max(1e-7, mu * 0.2)
                elif act < 0.3 * pred: mu *= 1.5
                df = act
                for r in range(nr):
                    nu[r] = W[r] * lin[r]
                    for i in range(n): Jo[r, i] = J[r, i]
                for i in range(n): go[i] = g[i]; st[i] = zn[i] - z[i]
                have = True
                for i in range(n): z[i] = zn[i]
                for r in range(nr): o[r] = o1[r]
                f = fn; T = Tn; vi = vn
                for i in range(4): ve[i] = ve1[i]
                done = True
                small = small + 1 if df < ftol else 0
                break
            mu = mu * 4.0
            if mu > 1e8 or pred < ftol * 0.01: break
        if not done or small >= 3: break
    for i in range(n): x[i] = z[i] * sc[i]
    for i in range(m - 1):
        j = 3 + 4 * i
        x[j] = x[j] % (2 * math.pi); x[j + 1] = min(100., max(1.1, math.exp(x[j + 1])))
        x[j + 2] = min(1 - 1e-3, max(1e-3, x[j + 2])); x[j + 3] = max(5., x[j + 3])
    x[0] = x[0] % 1.0; x[1] = min(.75, max(.25, x[1]))
    return f, T, nrm(o, m, 0.0), vi, ve
