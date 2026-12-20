"""Transfer table: for every asteroid i (mass >= MMIN) and departure day s on a grid, the best
next targets (a fixed quota per material), each with its price-optimal time of flight and exact DV.
Candidates come from a Clohessy-Wiltshire filter in curvilinear coordinates and are then
re-evaluated with exact Lambert arcs."""
import os, sys, time
import numpy as np
from numba import njit, prange
import astro
from astro import FM, MASS, MAT, SMA, EL, MEANMO, DAY, T_END, _dv, _eph, gather, dv_fan

MMIN = float(os.environ.get("MTB_MMIN", 0.3))
DS = 2                                     # departure grid [days]
NS = int(T_END) // DS + 1                  # 0,2,...,1826
QUOTA = np.array([14, 8, 14, 12])          # kept targets per material type
KC = int(QUOTA.sum())
TQ = 0.25                                  # tof quantum [days]
TOFS = np.array([3, 4, 5, 6, 8, 10, 12, 15, 18, 22, 26, 31], dtype=np.int64)
# reference prices used only to rank candidates (value per mined unit / per day / per 10 km/s)
P_REF = np.array([0.30, 0.40, 0.30, 0.34]); LT_REF = 0.0061; LF_REF = 0.34

UNI = np.concatenate([np.where((MAT == k) & (MASS >= MMIN))[0] for k in range(4)])   # sorted by type
NU = len(UNI)
TYPE_LO = np.array([np.searchsorted(MAT[UNI], k) for k in range(5)])
UMASS = MASS[UNI]; UMAT = MAT[UNI]; UEL = EL[UNI]
CACHE = os.environ.get("MTB_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache"))


@njit(fastmath=FM, error_model="numpy", parallel=True, cache=True)
def cyl_states(el, nd):
    N = el.shape[0]
    out = np.empty((nd, 6, N), np.float32)
    for d in prange(nd):
        for j in range(N):
            x, y, z, u, v, w = _eph(el[j, 0], el[j, 1], el[j, 2], el[j, 3], el[j, 4], el[j, 5], el[j, 6], el[j, 7], el[j, 8], el[j, 9], float(d))
            r = np.sqrt(x*x + y*y)
            out[d, 0, j] = r / 86400e3
            out[d, 1, j] = np.arctan2(y, x)
            out[d, 2, j] = z / 86400e3
            out[d, 3, j] = (x*u + y*v) / r / 1e3
            out[d, 4, j] = (x*v - y*u) / (r*r) * 86400.0
            out[d, 5, j] = w / 1e3
    return out


@njit(fastmath=FM, error_model="numpy", cache=True)
def cw_filter(ci, cj, i, R, n, T, gain, lt, lf, best, btof, itof):
    """best[j] = max(best[j], gain_j - lt*T - lf*DV_j) with DV from the linearized dynamics."""
    f4 = np.float32
    ph = n * T; s = np.sin(ph); c = np.cos(ph)
    x0 = ci[0, i] - R; z0 = ci[2, i]
    a11 = s / n; a12 = 2 * (1 - c) / n; a21 = -a12; a22 = (4 * s - 3 * ph) / n
    det = a11 * a22 - a12 * a21
    i11 = f4(a22 / det); i12 = f4(-a12 / det); i21 = f4(-a21 / det); i22 = f4(a11 / det)
    cx = f4((4 - 3 * c) * x0 + R); cy = f4(6 * (s - ph) * x0)
    ux = f4(ci[3, i]); uy = f4(R * ci[4, i] - R * n); uz = f4(ci[5, i])
    gx = f4(3 * n * s * x0); gy = f4(-6 * n * (1 - c) * x0)
    c1 = f4(c); s2 = f4(2 * s); c43 = f4(4 * c - 3)
    iz = f4(n / s); cz = f4(c * z0); gz = f4(-n * s * z0)
    th = f4(ci[1, i] + ph); R4 = f4(R); Rn = f4(R * n)
    tp = f4(6.283185307179586); itp = f4(1 / 6.283185307179586); h = f4(0.5)
    l0 = f4(lt * T); l1 = f4(lf / 10.0); it = np.int8(itof)
    r_ = cj[0]; t_ = cj[1]; z_ = cj[2]; vr = cj[3]; om = cj[4]; vz = cj[5]
    for j in range(r_.shape[0]):
        dth = t_[j] - th
        dth -= tp * np.floor(dth * itp + h)
        wx = r_[j] - cx
        wy = R4 * dth - cy
        vx = i11 * wx + i12 * wy
        vy = i21 * wx + i22 * wy
        v_z = iz * (z_[j] - cz)
        ax = vx - ux; ay = vy - uy; az = v_z - uz
        bx = gx + c1 * vx + s2 * vy - vr[j]
        by = gy - s2 * vx + c43 * vy - (R4 * om[j] - Rn)
        bz = gz + c1 * v_z - vz[j]
        dv = np.sqrt(ax*ax + ay*ay + az*az) + np.sqrt(bx*bx + by*by + bz*bz)
        v = gain[j] - l0 - l1 * dv
        up = v > best[j]
        best[j] = v if up else best[j]
        btof[j] = it if up else btof[j]


@njit(cache=True)
def top_select(best, lo, hi, m, idx, val):
    """indices of the m largest best[lo:hi] (descending, insertion into a short sorted list)."""
    k = 0
    thr = np.float32(-1e9)
    for j in range(lo, hi):
        v = best[j]
        if v > thr:
            p = k if k < m else m - 1
            while p > 0 and val[p - 1] < v:
                val[p] = val[p - 1]; idx[p] = idx[p - 1]; p -= 1
            val[p] = v; idx[p] = j
            if k < m:
                k += 1
            if k == m:
                thr = val[m - 1]
    return k


@njit(fastmath=FM, error_model="numpy", cache=True)
def exact_refine(uel, i, s, idx, tof0, k, lt, lf, tof, dv, wrk, E):
    """Optimize tof of k candidates for cost lt*tof+lf*DV/1e4 with exact arcs, on the TQ grid."""
    a = _eph(uel[i, 0], uel[i, 1], uel[i, 2], uel[i, 3], uel[i, 4], uel[i, 5], uel[i, 6], uel[i, 7], uel[i, 8], uel[i, 9], s)
    gather(uel, idx, k, E)
    nm = 7
    for m in range(nm):
        if m < 5:
            fac = (0.80, 0.90, 1.0, 1.12, 1.25)[m]
            for c in range(k):
                wrk[m, c] = tof0[c] * fac
        elif m == 5:                       # parabola through the best interior triple
            for c in range(k):
                b = 1
                for q in (2, 3):
                    if wrk[10 + q, c] < wrk[10 + b, c]:
                        b = q
                x0 = wrk[b - 1, c]; x1 = wrk[b, c]; x2 = wrk[b + 1, c]
                f0 = wrk[10 + b - 1, c]; f1 = wrk[10 + b, c]; f2 = wrk[10 + b + 1, c]
                p = (x1 - x0) * (f1 - f2); q_ = (x1 - x2) * (f1 - f0)
                den = p - q_
                t = x1 - 0.5 * ((x1 - x0) * p - (x1 - x2) * q_) / den if den != 0 else x1
                t = min(max(t, x0), x2) if f1 <= f0 and f1 <= f2 else (x0 if f0 < f2 else x2)
                wrk[5, c] = np.floor(t / 0.25 + 0.5) * 0.25
        else:
            for c in range(k):
                b = 0
                for q in range(1, 6):
                    if wrk[10 + q, c] < wrk[10 + b, c]:
                        b = q
                t = np.floor(wrk[b, c] / 0.25 + 0.5) * 0.25
                if t == wrk[5, c]:
                    t -= 0.75
                wrk[6, c] = max(t, 1.0)
        dv_fan(a, E, s, wrk[m], wrk[20 + m], k)
        for c in range(k):
            wrk[10 + m, c] = lt * wrk[m, c] + lf * 1e-4 * wrk[20 + m, c]
    for c in range(k):
        b = 5 if wrk[15, c] <= wrk[16, c] else 6
        tof[c] = wrk[b, c]; dv[c] = wrk[20 + b, c]


@njit(parallel=True, cache=True)
def build(uel, cyl, sma, mm, umass, umat, tlo, quota, tofs, s0, s1, ds, pref, lt, lf, oj, ot, od):
    N = uel.shape[0]
    KC = quota.sum()
    gain = np.empty(N, np.float32)
    for j in range(N):
        gain[j] = umass[j] * (pref[umat[j]] - 30 * lt)
    for i in prange(N):
        best = np.empty(N, np.float32); bt = np.empty(N, np.int8)
        idx = np.empty(64, np.int64); val = np.empty(64, np.float32)
        t0 = np.empty(64); tof = np.empty(64); dv = np.empty(64); wrk = np.empty((30, 64)); E = np.empty((10, 64))
        cst = np.empty(64)
        R = sma[i] / 86400e3; n = mm[i] * 86400.0
        for si in range(s0, s1):
            s = si * ds
            best[:] = np.float32(-1e9); bt[:] = 0
            for q in range(len(tofs)):
                T = tofs[q]
                if s + T > 1827:
                    continue
                cw_filter(cyl[s], cyl[s + T], i, R, n, float(T), gain, lt, lf, best, bt, q)
            best[i] = np.float32(-1e9)
            o = 0
            for k in range(4):
                m = min(64, 2 * quota[k] + 8)
                c = top_select(best, tlo[k], tlo[k + 1], m, idx, val)
                for q in range(c):
                    t0[q] = tofs[bt[idx[q]]]
                exact_refine(uel, i, float(s), idx, t0, c, lt, lf, tof, dv, wrk, E)
                for q in range(c):
                    cst[q] = -(gain[idx[q]] - lt * tof[q] - lf * 1e-4 * dv[q])
                    if s + tof[q] > 1827.0 or not (dv[q] < 9000):
                        cst[q] = 1e9
                od_ = np.argsort(cst[:c])
                for q in range(quota[k]):
                    if q < c and cst[od_[q]] < 1e8:
                        e = od_[q]
                        oj[si, i, o] = idx[e]; ot[si, i, o] = np.uint8(tof[e] / 0.25 + 0.5); od[si, i, o] = np.uint16(dv[e])
                    else:
                        oj[si, i, o] = -1; ot[si, i, o] = 255; od[si, i, o] = 65535
                    o += 1


def open_table(mode="r"):
    f = lambda n, t: np.memmap(f"{CACHE}/{n}_{NU}_{DS}_{KC}.bin", t, mode, shape=(NS, NU, KC))
    return f("tj", np.int16), f("tt", np.uint8), f("td", np.uint16)


def main():
    os.makedirs(CACHE, exist_ok=True)
    print("universe", NU, TYPE_LO, "grid", NS, "cands", KC, "GB", NU * NS * KC * 5 / 1e9, flush=True)
    cyl = cyl_states(UEL, int(T_END) + 1)
    tj, tt, td = open_table("w+")
    t = time.time()
    step = 40
    for a in range(0, NS, step):
        build(UEL, cyl, SMA[UNI], MEANMO[UNI], UMASS, UMAT, TYPE_LO, QUOTA, TOFS, a, min(NS, a + step), DS, P_REF, LT_REF, LF_REF, tj, tt, td)
        if a % 200 == 0:
            print(f"  {a}/{NS} {time.time()-t:.0f}s", flush=True)
    tj.flush(); tt.flush(); td.flush()
    print(f"table done {time.time()-t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
