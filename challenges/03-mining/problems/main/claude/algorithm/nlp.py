"""Timing optimizer. For a fixed visiting order it maximizes J = min(material totals) over all
arrival times, departure times and mined amounts, with the propellant tank modelled exactly.
Primal-dual interior point; the KKT matrix is banded (half-bandwidth 5) plus a 4x4 border, so one
iteration costs ~50 us. The converged multipliers are the prices of time, fuel and materials."""
import numpy as np
from numba import njit
from astro import FM, EL, MASS, MAT, T_END, _eph, _dv, gather, leg_dv

NC = 8          # inequality constraints per visit
TMIN = 0.5      # smallest time of flight allowed here (official limit is 0.1)
HFD = 0.02
MARG = 1e-6     # safety margin on tank and final date, so converged points pass the exact check
REF = np.array([0.30, 0.40, 0.30, 0.34, 0.0061])     # nominal prices: materials, fuel, day


@njit(fastmath=FM, error_model="numpy", cache=True)
def legs_fd(E, n, s, a, D, G1, G2, H11, H12, H22, W):
    """DV/1e4 and its gradient/Hessian wrt (departure s[i-1], arrival a[i]) for legs i=1..n."""
    h = HFD
    for q in range(6):
        ds = (0.0, h, -h, 0.0, 0.0, h)[q]
        da = (0.0, 0.0, 0.0, h, -h, h)[q]
        w = W[q]
        for i in range(n):
            ts = s[i] + ds; ta = a[i + 1] + da
            x = _eph(E[0, i], E[1, i], E[2, i], E[3, i], E[4, i], E[5, i], E[6, i], E[7, i], E[8, i], E[9, i], ts)
            y = _eph(E[0, i+1], E[1, i+1], E[2, i+1], E[3, i+1], E[4, i+1], E[5, i+1], E[6, i+1], E[7, i+1], E[8, i+1], E[9, i+1], ta)
            p, r = _dv(x[0], x[1], x[2], x[3], x[4], x[5], y[0], y[1], y[2], y[3], y[4], y[5], ta - ts)
            d = p + r
            w[i] = (d if d < 1e7 else 1e7) * 1e-4
    for i in range(n):
        f0 = W[0, i]; sp = W[1, i]; sm = W[2, i]; ap = W[3, i]; am = W[4, i]; pp = W[5, i]
        D[i + 1] = f0
        G1[i + 1] = (sp - sm) / (2 * h); G2[i + 1] = (ap - am) / (2 * h)
        a11 = (sp - 2 * f0 + sm) / (h * h); a22 = (ap - 2 * f0 + am) / (h * h)
        a12 = (pp - sp - ap + f0) / (h * h) - 0.0
        # remove the first-order bias of the one-sided cross difference: fine for a modified Newton step
        tr = 0.5 * (a11 + a22); df = 0.5 * (a11 - a22); rt = np.sqrt(df * df + a12 * a12) + 1e-300
        l1 = tr + rt; l2 = tr - rt
        l1 = l1 if l1 > 0 else 0.0; l2 = l2 if l2 > 0 else 0.0
        # projector form of the PSD-clipped matrix
        c2 = 0.5 * (1 + df / rt); s2 = 1 - c2; cs = 0.5 * a12 / rt
        H11[i + 1] = l1 * c2 + l2 * s2; H22[i + 1] = l1 * s2 + l2 * c2; H12[i + 1] = (l1 - l2) * cs


@njit(fastmath=FM, error_model="numpy", cache=True)
def _chol(B, N):
    """in-place banded Cholesky, B[r, d] = K[r, r-d], d=0..5"""
    for r in range(N):
        for d in range(min(5, r), -1, -1):
            c = r - d
            v = B[r, d]
            for k in range(max(0, r - 5), c):
                v -= B[r, r - k] * B[c, c - k]
            if d > 0:
                B[r, d] = v / B[c, 0]
            else:
                if v <= 1e-300:
                    return False
                B[r, 0] = np.sqrt(v)
    return True


@njit(fastmath=FM, error_model="numpy", cache=True)
def _solve(B, N, x):
    for r in range(N):
        v = x[r]
        for d in range(1, min(5, r) + 1):
            v -= B[r, d] * x[r - d]
        x[r] = v / B[r, 0]
    for r in range(N - 1, -1, -1):
        v = x[r]
        for d in range(1, min(5, N - 1 - r) + 1):
            v -= B[r + d, d] * x[r + d]
        x[r] = v / B[r, 0]


@njit(cache=True)
def _solve4(A, b):
    n = 4
    for i in range(n):
        p = i
        for r in range(i + 1, n):
            if abs(A[r, i]) > abs(A[p, i]):
                p = r
        if p != i:
            for c in range(n):
                t = A[i, c]; A[i, c] = A[p, c]; A[p, c] = t
            t = b[i]; b[i] = b[p]; b[p] = t
        for r in range(i + 1, n):
            f = A[r, i] / A[i, i]
            for c in range(i, n):
                A[r, c] -= f * A[i, c]
            b[r] -= f * b[i]
    for i in range(n - 1, -1, -1):
        for c in range(i + 1, n):
            b[i] -= A[i, c] * b[c]
        b[i] /= A[i, i]


@njit(error_model="numpy", cache=True)
def solve_times(seq, n, s, a, q, f, mu0, maxit, tol, zout, pout, rho=0.0, ref=REF):
    """seq[0..n] asteroid ids (seq[0] = start). s,a,q,f (len n+1) hold the initial guess on entry and the
    solution on exit. The objective is (1-rho)*J + rho*(ref[0:3].m + ref[4]*(T-a_n) + ref[3]*f_n): rho > 0 keeps
    all prices meaningful when a schedule has slack. zout[n+1, 8] multipliers, pout[5] = material prices, horizon price, iterations.
    Returns J (or -1 if it failed)."""
    el = EL; N = 4 * n + 1
    E = np.empty((10, n + 1)); gather(el, seq, n + 1, E)
    M = np.empty(n + 1); ty = np.empty(n + 1, np.int64)
    for i in range(n + 1):
        M[i] = MASS[seq[i]]; ty[i] = MAT[seq[i]]
    D = np.zeros(n + 1); G1 = np.zeros(n + 1); G2 = np.zeros(n + 1)
    H11 = np.zeros(n + 1); H12 = np.zeros(n + 1); H22 = np.zeros(n + 1); W6 = np.empty((6, n + 1))
    c = np.zeros((n + 1, NC)); w = np.ones((n + 1, NC)); z = np.zeros((n + 1, NC))
    cg = np.zeros(5); wg = np.ones(5); zg = np.zeros(5)          # 3 materials, horizon, s0>=0
    B = np.zeros((N, 6)); r = np.zeros(N); R = np.zeros((3, N))
    A4 = np.empty((4, 4)); b4 = np.empty(4)
    dw = np.zeros((n + 1, NC)); dz = np.zeros((n + 1, NC)); dwg = np.zeros(5); dzg = np.zeros(5)
    m = NC * n + 5
    J = 0.0; mu = mu0; a_prev = 1.0
    for it in range(maxit):
        legs_fd(E, n, s, a, D, G1, G2, H11, H12, H22, W6)
        tot0 = tot1 = tot2 = 0.0
        for i in range(1, n + 1):
            fu = 1.0 if ty[i] == 3 else 0.0
            fp = f[i - 1] if i > 1 else 1.0
            c[i, 0] = s[i] - a[i] - 30 * q[i]
            c[i, 1] = q[i]
            c[i, 2] = M[i] - q[i]
            c[i, 3] = a[i] - s[i - 1] - TMIN
            c[i, 4] = (fp - D[i] if fu > 0 else f[i]) - MARG
            c[i, 5] = 1 - f[i]
            c[i, 6] = fp - D[i] + fu * q[i] - f[i]
            c[i, 7] = 60 - s[i] + a[i]
            if ty[i] == 0: tot0 += q[i]
            elif ty[i] == 1: tot1 += q[i]
            elif ty[i] == 2: tot2 += q[i]
        if it == 0:
            J = min(tot0, tot1, tot2) - 0.05
        cg[0] = tot0 - J; cg[1] = tot1 - J; cg[2] = tot2 - J
        cg[3] = T_END - MARG - a[n]; cg[4] = s[0]
        if it == 0:
            for i in range(1, n + 1):
                for k in range(NC):
                    lo = 0.3 if k in (0, 3, 7) else 0.02
                    w[i, k] = max(c[i, k], lo); z[i, k] = mu / w[i, k]
            for k in range(5):
                lo = 0.3 if k >= 3 else 0.05
                wg[k] = max(cg[k], lo); zg[k] = mu / wg[k]
        # residuals and convergence
        rpm = 0.0; gap = 0.0
        for i in range(1, n + 1):
            for k in range(NC):
                rpm = max(rpm, abs(c[i, k] - w[i, k])); gap += w[i, k] * z[i, k]
        for k in range(5):
            rpm = max(rpm, abs(cg[k] - wg[k])); gap += wg[k] * zg[k]
        if gap < tol and rpm < 1e-7:
            break
        if it > 0:
            sg = 0.1 if a_prev > 0.9 else (0.25 if a_prev > 0.5 else 0.6)
            mu = max(sg * gap / m, 0.05 * tol / m)
        # banded normal matrix
        B[:] = 0.0; r[:] = 0.0; R[:] = 0.0
        for i in range(1, n + 1):
            b = 4 * i - 3                                   # a,q,s,f = b..b+3 ; s_prev=b-2, f_prev=b-1 (s0 = 0 for i=1)
            sp = b - 2 if i > 1 else 0
            fu = 1.0 if ty[i] == 3 else 0.0
            # curvature
            om = z[i, 6] + (z[i, 4] if fu > 0 else 0.0)
            B[sp, 0] += om * H11[i]; B[b, 0] += om * H22[i]; B[b, b - sp] += om * H12[i]
            k = 0; t = z[i, 0] / w[i, 0]; g = mu / w[i, 0] - t * (c[i, 0] - w[i, 0])
            B[b, 0] += t; B[b+1, 0] += 900 * t; B[b+2, 0] += t; B[b+1, 1] += 30 * t; B[b+2, 2] -= t; B[b+2, 1] -= 30 * t
            r[b] -= g; r[b+1] -= 30 * g; r[b+2] += g
            t = z[i, 1] / w[i, 1]; g = mu / w[i, 1] - t * (c[i, 1] - w[i, 1]); B[b+1, 0] += t; r[b+1] += g
            t = z[i, 2] / w[i, 2]; g = mu / w[i, 2] - t * (c[i, 2] - w[i, 2]); B[b+1, 0] += t; r[b+1] -= g
            t = z[i, 3] / w[i, 3]; g = mu / w[i, 3] - t * (c[i, 3] - w[i, 3])
            B[b, 0] += t; B[sp, 0] += t; B[b, b - sp] -= t; r[b] += g; r[sp] -= g
            t = z[i, 4] / w[i, 4]; g = mu / w[i, 4] - t * (c[i, 4] - w[i, 4])
            if fu > 0:                                      # f_prev - D >= 0
                x1 = -G1[i]; x2 = -G2[i]
                B[sp, 0] += t * x1 * x1; B[b, 0] += t * x2 * x2; B[b, b - sp] += t * x1 * x2
                r[sp] += g * x1; r[b] += g * x2
                if i > 1:
                    B[b-1, 0] += t; B[b-1, 1] += t * x1; B[b, 1] += t * x2; r[b-1] += g
            else:
                B[b+3, 0] += t; r[b+3] += g
            t = z[i, 5] / w[i, 5]; g = mu / w[i, 5] - t * (c[i, 5] - w[i, 5]); B[b+3, 0] += t; r[b+3] -= g
            t = z[i, 6] / w[i, 6]; g = mu / w[i, 6] - t * (c[i, 6] - w[i, 6])
            x1 = -G1[i]; x2 = -G2[i]
            B[sp, 0] += t * x1 * x1; B[b, 0] += t * x2 * x2; B[b, b - sp] += t * x1 * x2
            B[b+1, 0] += t * fu; B[b+1, 1] += t * fu * x2
            B[b+3, 0] += t; B[b+3, 3] -= t * x2; B[b+3, 2] -= t * fu
            r[sp] += g * x1; r[b] += g * x2; r[b+1] += g * fu; r[b+3] -= g
            if i > 1:
                B[b+1, 3] += t * fu * x1; B[b+3, 5] -= t * x1
                B[b-1, 0] += t; B[b-1, 1] += t * x1; B[b, 1] += t * x2; B[b+1, 2] += t * fu; B[b+3, 4] -= t
                r[b-1] += g
            else:
                B[b+1, 2] += t * fu * x1; B[b+3, 4] -= t * x1
            t = z[i, 7] / w[i, 7]; g = mu / w[i, 7] - t * (c[i, 7] - w[i, 7])
            B[b, 0] += t; B[b+2, 0] += t; B[b+2, 2] -= t; r[b] += g; r[b+2] -= g
            if ty[i] < 3:
                R[ty[i], b+1] = 1.0
                r[b+1] += rho * ref[ty[i]]
        b = 4 * n - 3
        r[b] -= rho * ref[4]; r[b+3] += rho * ref[3]
        t = zg[3] / wg[3]; g = mu / wg[3] - t * (cg[3] - wg[3]); B[b, 0] += t; r[b] -= g
        t = zg[4] / wg[4]; g = mu / wg[4] - t * (cg[4] - wg[4]); B[0, 0] += t; r[0] += g
        for i in range(N):
            B[i, 0] += 1e-10
        if not _chol(B, N):
            return -1.0
        _solve(B, N, r)
        for k in range(3):
            _solve(B, N, R[k])
        # border: new material duals nu_k and dJ
        for k in range(3):
            v = 0.0
            for i in range(1, n + 1):
                if ty[i] == k: v += r[4 * i - 2]
            b4[k] = mu / zg[k] - (cg[k] - wg[k]) - v
            for l in range(3):
                v = 0.0
                for i in range(1, n + 1):
                    if ty[i] == k: v += R[l, 4 * i - 2]
                A4[k, l] = v + (wg[k] / zg[k] if k == l else 0.0)
            A4[k, 3] = -1.0; A4[3, k] = 1.0
        A4[3, 3] = 0.0; b4[3] = 1.0 - rho
        _solve4(A4, b4)
        for j in range(N):
            r[j] += b4[0] * R[0, j] + b4[1] * R[1, j] + b4[2] * R[2, j]
        dJ = b4[3]
        if not (abs(dJ) < 1e6):
            return -1.0
        # slack and dual steps
        ap = 1.0; ad = 1.0; tmax = 0.0
        t0 = t1 = t2 = 0.0
        for i in range(1, n + 1):
            b = 4 * i - 3
            sp = b - 2 if i > 1 else 0
            fu = 1.0 if ty[i] == 3 else 0.0
            da = r[b]; dq = r[b+1]; ds = r[b+2]; df = r[b+3]; dsp = r[sp]; dfp = r[b-1] if i > 1 else 0.0
            dD = G1[i] * dsp + G2[i] * da
            dw[i, 0] = ds - da - 30 * dq; dw[i, 1] = dq; dw[i, 2] = -dq; dw[i, 3] = da - dsp
            dw[i, 4] = dfp - dD if fu > 0 else df
            dw[i, 5] = -df; dw[i, 6] = dfp - dD + fu * dq - df; dw[i, 7] = da - ds
            tmax = max(tmax, abs(da), abs(ds))
            if ty[i] == 0: t0 += dq
            elif ty[i] == 1: t1 += dq
            elif ty[i] == 2: t2 += dq
            for k in range(NC):
                dw[i, k] += c[i, k] - w[i, k]
                dz[i, k] = mu / w[i, k] - z[i, k] - z[i, k] / w[i, k] * dw[i, k]
                if dw[i, k] < 0: ap = min(ap, -0.995 * w[i, k] / dw[i, k])
                if dz[i, k] < 0: ad = min(ad, -0.995 * z[i, k] / dz[i, k])
        dwg[0] = t0 - dJ; dwg[1] = t1 - dJ; dwg[2] = t2 - dJ; dwg[3] = -r[4 * n - 3]; dwg[4] = r[0]
        for k in range(5):
            dwg[k] += cg[k] - wg[k]
            dzg[k] = mu / wg[k] - zg[k] - zg[k] / wg[k] * dwg[k]
            if dwg[k] < 0: ap = min(ap, -0.995 * wg[k] / dwg[k])
            if dzg[k] < 0: ad = min(ad, -0.995 * zg[k] / dzg[k])
        if tmax * ap > 5.0:
            ap = 5.0 / tmax
        a_prev = min(ap, ad)
        s[0] += ap * r[0]
        for i in range(1, n + 1):
            b = 4 * i - 3
            a[i] += ap * r[b]; q[i] += ap * r[b+1]; s[i] += ap * r[b+2]; f[i] += ap * r[b+3]
            for k in range(NC):
                w[i, k] += ap * dw[i, k]; z[i, k] += ad * dz[i, k]
        J += ap * dJ
        for k in range(5):
            wg[k] += ap * dwg[k]; zg[k] += ad * dzg[k]
    for i in range(1, n + 1):
        for k in range(NC):
            zout[i, k] = z[i, k]
    pout[0] = zg[0] + rho * ref[0]; pout[1] = zg[1] + rho * ref[1]; pout[2] = zg[2] + rho * ref[2]
    pout[3] = zg[3] + rho * ref[4]; pout[4] = it
    pout[5] = (1 - rho) * J + rho * (ref[0] * tot0 + ref[1] * tot1 + ref[2] * tot2 + ref[4] * (T_END - a[n]) + ref[3] * f[n])
    if gap > 1e-2 or rpm > 1e-3:
        return -1.0
    return J


@njit(error_model="numpy", cache=True)
def simulate(seq, n, s, a, dwell, fpath):
    """Same logic as the official fitness for visits 1..n: returns J (0 if any leg is infeasible).
    dwell[i] = days at asteroid i (time_spent_mining); s is recomputed as a+dwell."""
    f = 1.0; m = np.zeros(4)
    fpath[0] = 1.0
    for i in range(1, n + 1):
        dep = a[i - 1] + dwell[i - 1]
        if a[i] - a[0] > T_END or a[i] > T_END or a[i] - dep < 0.1 or dwell[i] < 0 or dwell[i] > 60:
            return 0.0
        f -= leg_dv(seq[i - 1], dep, seq[i], a[i]) * 1e-4
        if not (f >= 0):
            return 0.0
        k = MAT[seq[i]]; x = min(MASS[seq[i]], dwell[i] / 30)
        m[k] += x
        if k == 3:
            f = min(1.0, f + x)
        fpath[i] = f
    return min(m[0], m[1], m[2])


@njit(error_model="numpy", cache=True)
def finalize(seq, n, s, a, q, dwell, fpath):
    """Turn an (interior) NLP solution into an exactly feasible schedule and score it."""
    dwell[0] = s[0] - 0.0
    a[0] = 0.0
    for i in range(1, n + 1):
        dwell[i] = min(60.0, s[i] - a[i]) if i < n else min(60.0, 30 * MASS[seq[i]] + 1e-9)
    return simulate(seq, n, s, a, dwell, fpath)
