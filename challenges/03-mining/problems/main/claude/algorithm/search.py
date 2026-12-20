"""Route search on the time-expanded transfer table.
  backward_dp : value-to-go H(i, s) under linear prices (relaxation: 2-cycle free, tank ignored)
  window_dp   : same, but ending in a rendezvous with a fixed asteroid B around a fixed date
  beam        : forward beam search over real routes (no revisits, real tank, exact DV), guided by H"""
import numpy as np
from numba import njit, prange
from astro import FM, _eph, _dv, gather, dv_fan, dv_fan_in, T_END
from table import DS, NS, NU, KC, UEL, UMASS, UMAT

NEG = np.float32(-1e9)


@njit(parallel=True, error_model="numpy", cache=True)
def backward_dp(tj, tt, td, umass, umat, pr, lf, pen, H, slo=0):
    """H[i, s, :] = best value, second best with another successor, successor of the best."""
    N = umass.shape[0]; ns = tj.shape[0]
    for s in range(ns - 1, slo - 1, -1):
        t0 = s * 2.0
        for i in prange(N):
            b1 = np.float32(0.0); b2 = np.float32(0.0); s1 = np.float32(-1.0)
            if s + 1 < ns:
                b1 = H[i, s+1, 0]; b2 = H[i, s+1, 1]; s1 = H[i, s+1, 2]
            for c in range(tj.shape[2]):
                j = tj[s, i, c]
                if j < 0:
                    continue
                arr = t0 + tt[s, i, c] * 0.25
                if arr > 1827.0:
                    continue
                v = umass[j] * pr[umat[j]] - lf * 1e-4 * td[s, i, c] - pen[j]
                x = (arr + 30 * umass[j]) * 0.5
                k = int(x)
                if k < ns - 1:
                    fr = x - k
                    h0 = H[j, k, 1] if H[j, k, 2] == i else H[j, k, 0]
                    h1 = H[j, k+1, 1] if H[j, k+1, 2] == i else H[j, k+1, 0]
                    v += h0 + fr * (h1 - h0)
                if v > b1:
                    if s1 != j:
                        b2 = b1
                    b1 = np.float32(v); s1 = np.float32(j)
                elif v > b2 and s1 != j:
                    b2 = np.float32(v)
            H[i, s, 0] = b1; H[i, s, 1] = b2; H[i, s, 2] = s1


@njit(cache=True)
def follow(tj, tt, td, umass, umat, pr, lf, pen, H, i, s0, out):
    """Greedy path extraction from the relaxed value function: out rows (j, arr, dv)."""
    n = 0; t = s0; prev = -1
    ns = tj.shape[0]
    while n < out.shape[0]:
        s = int(t * 0.5 + 0.5)
        if s >= ns: break
        bv = 1e-6; bc = -1; bs = s
        for s_ in range(s, min(s + 2, ns)):
            for c in range(tj.shape[2]):
                j = tj[s_, i, c]
                if j < 0 or j == prev: continue
                arr = s_ * 2.0 + tt[s_, i, c] * 0.25
                if arr > 1827.0: continue
                v = umass[j] * pr[umat[j]] - lf * 1e-4 * td[s_, i, c] - pen[j]
                x = (arr + 30 * umass[j]) * 0.5; k = int(x)
                if k < ns - 1:
                    fr = x - k
                    h0 = H[j, k, 1] if H[j, k, 2] == i else H[j, k, 0]
                    h1 = H[j, k+1, 1] if H[j, k+1, 2] == i else H[j, k+1, 0]
                    v += h0 + fr * (h1 - h0)
                if v > bv:
                    bv = v; bc = c; bs = s_
        if bc < 0: break
        j = tj[bs, i, bc]; arr = bs * 2.0 + tt[bs, i, bc] * 0.25
        out[n, 0] = j; out[n, 1] = arr; out[n, 2] = td[bs, i, bc]; n += 1
        prev = i; i = j; t = arr + 30 * umass[j]
        if arr + 30 * umass[j] > 1827: break
    return n


@njit(error_model="numpy", cache=True)
def earliest(tj, tt, umass, blocked, src_i, src_t, sA, sB, E):
    """E[i] = earliest day a ship could be ready to leave i, starting from any source (asteroid row, day)."""
    N = umass.shape[0]
    E[:] = 1e9
    for k in range(len(src_i)):
        E[src_i[k]] = min(E[src_i[k]], src_t[k])
    for s in range(sA, sB + 1):
        for i in range(N):
            d = 2.0 * s - E[i]
            if d < -1.0 or d > 13.0: continue                # relax during the first two weeks after reaching i
            for c in range(tj.shape[2]):
                j = tj[s, i, c]
                if j < 0 or blocked[j]: continue
                t = 2.0 * s + tt[s, i, c] * 0.25 + 30 * umass[j]
                if t < E[j]: E[j] = t


@njit(error_model="numpy", cache=True)
def window_dp(tj, tt, td, uel, umass, umat, gainv, lf, blocked, B, aB, ltB, quadB, sA, sB, H, cols, ready):
    """Fill (using only the table columns `cols`) H[i, s-sA] for grid steps sA..sB: best value of a route from (i, 2s) to asteroid row B arriving near aB."""
    N = uel.shape[0]; nw = sB - sA + 1
    E = np.empty((10, N)); dv = np.empty(N); tf = np.empty(N); ids = np.arange(N)
    gather(uel, ids, N, E)
    for k in range(nw):
        for i in range(N):
            H[i, k, 0] = NEG; H[i, k, 1] = NEG; H[i, k, 2] = -1
    sh = (-3.0, 0.0, 3.0)
    for q in range(3):
        a = aB + sh[q]
        if a > T_END: continue
        b = _eph(B[0], B[1], B[2], B[3], B[4], B[5], B[6], B[7], B[8], B[9], a)
        for s in range(sA, sB + 1):
            T = a - 2.0 * s
            if T < 2.0 or T > 40.0: continue
            tf[:] = T
            dv_fan_in(b, E, a, tf, dv, N)
            k = s - sA
            for i in range(N):
                v = -lf * 1e-4 * dv[i] - ltB * sh[q] - quadB * sh[q] * sh[q]
                if v > H[i, k, 0] and dv[i] < 8000 and not blocked[i]:
                    H[i, k, 0] = np.float32(v); H[i, k, 2] = -2; H[i, k, 1] = np.float32(v)
    for s in range(sB, sA - 1, -1):
        k0 = s - sA
        for i in range(N):
            if blocked[i] or 2.0 * s < ready[i] - 4.0: continue
            b1 = H[i, k0, 0]; b2 = H[i, k0, 1]; s1 = H[i, k0, 2]
            if k0 + 1 < nw and H[i, k0+1, 0] > b1:
                b1 = H[i, k0+1, 0]; b2 = max(b2, H[i, k0+1, 1]); s1 = H[i, k0+1, 2]
            for c in cols:
                j = tj[s, i, c]
                if j < 0 or blocked[j]: continue
                x = (s * 2.0 + tt[s, i, c] * 0.25 + 30 * umass[j]) * 0.5
                k = int(x) - sA
                if k >= nw: continue
                h0 = H[j, k, 1] if H[j, k, 2] == i else H[j, k, 0]
                if h0 < -1e8:
                    continue
                if k + 1 < nw:
                    h1 = H[j, k+1, 1] if H[j, k+1, 2] == i else H[j, k+1, 0]
                    if h1 > -1e8:
                        h0 += (x - int(x)) * (h1 - h0)
                v = gainv[j] - lf * 1e-4 * td[s, i, c] + h0
                if v > b1:
                    if s1 != j: b2 = b1
                    b1 = np.float32(v); s1 = np.float32(j)
                elif v > b2 and s1 != j:
                    b2 = np.float32(v)
            H[i, k0, 0] = b1; H[i, k0, 1] = b2; H[i, k0, 2] = s1


@njit(cache=True)
def kth_largest(x, n, k, tmp):
    for i in range(n): tmp[i] = x[i]
    return np.partition(tmp[:n], n - k)[n - k]


@njit(error_model="numpy", cache=True)
def beam(tj, tt, uel, umass, umat, gainv, lf, pr, lbal, blocked, H, hs0, hs1,
         st_i, st_t, st_f, st_m, W, percap, Brow, aB, ltB, quadB, lbalf, t_stop, nfin, noise, seed,
         nodes_i, nodes_p, nodes_a, nodes_t, fin_node, fin_a, fin_v):
    """Forward beam. States live in 1-day buckets of their departure time; every bucket keeps its W best by
    g + H. gainv[j] = price value of fully mining j. hs0/hs1: first/last grid step stored in H.
    Brow (10 orbital numbers) = rendezvous target, or Brow[0] = 0 for the open-ended horizon.
    Returns (#nodes, #finals)."""
    np.random.seed(seed)
    RB = 96; CAP = 3 * W + 64
    c_i = np.empty((RB, CAP), np.int32); c_p = np.empty((RB, CAP), np.int32)
    c_x = np.empty((RB, CAP, 8), np.float32)                # t_dep, f, m0, m1, m2, g, score, t_arr (relative to t_ref)
    cnt = np.zeros(RB, np.int64); thr = np.full(RB, NEG)
    nn = 0; nf = 0; fmin = -1e18
    maxn = nodes_i.shape[0]
    tmp = np.empty(CAP, np.float32); sc = np.empty(CAP, np.float32)
    cand = np.empty(KC, np.int64); ctf = np.empty(KC); cdv = np.empty(KC); E = np.empty((10, KC))
    used = np.zeros(umass.shape[0], np.int32); stamp = 0
    percnt = np.zeros(umass.shape[0], np.int32)
    ctf2 = np.empty(16); cdv2 = np.empty(16); E2 = np.empty((10, 16)); chain = np.empty(128, np.int64)
    end_mode = Brow[0] == 0.0
    tref = np.floor(st_t.min())
    for k in range(len(st_i)):
        b = int(st_t[k] - tref) % RB
        if cnt[b] < CAP and st_t[k] - tref < RB - 1:
            e = cnt[b]; cnt[b] += 1
            c_i[b, e] = st_i[k]; c_p[b, e] = -1
            hk = min(max(int(st_t[k] * 0.5 + 0.5), hs0), hs1) - hs0
            g = lf * st_f[k] + pr[0] * st_m[k, 0] + pr[1] * st_m[k, 1] + pr[2] * st_m[k, 2]
            c_x[b, e, 0] = st_t[k] - tref; c_x[b, e, 1] = st_f[k]; c_x[b, e, 2] = st_m[k, 0]; c_x[b, e, 3] = st_m[k, 1]; c_x[b, e, 4] = st_m[k, 2]
            c_x[b, e, 5] = g; c_x[b, e, 6] = g + H[st_i[k], hk, 0]; c_x[b, e, 7] = st_t[k] - tref
    if not end_mode:
        for q in range(13):
            for r in range(10): E2[r, q] = Brow[r]
    day = 0
    while True:
        tday = tref + day
        if tday > t_stop: break
        b = day % RB
        n = cnt[b]
        if n > 0:
            for e in range(n): sc[e] = c_x[b, e, 6]
            order = np.argsort(-sc[:n])
            kept = 0
            for oi in range(n):
                if kept >= W: break
                e = order[oi]
                i = c_i[b, e]
                if sc[e] < -1e8: break
                if percnt[i] >= percap: continue
                percnt[i] += 1
                kept += 1
                if nn >= maxn: break
                # promote to node
                nd = nn; nn += 1
                t = tref + np.float64(c_x[b, e, 0]); fl = np.float64(c_x[b, e, 1]); g = np.float64(c_x[b, e, 5])
                nodes_i[nd] = i; nodes_p[nd] = c_p[b, e]; nodes_a[nd] = tref + c_x[b, e, 7]; nodes_t[nd] = t
                stamp += 1
                p = nd
                while p >= 0:
                    used[nodes_i[p]] = stamp; p = nodes_p[p]
                a = _eph(uel[i, 0], uel[i, 1], uel[i, 2], uel[i, 3], uel[i, 4], uel[i, 5], uel[i, 6], uel[i, 7], uel[i, 8], uel[i, 9], t)
                # closing leg to B
                if not end_mode and aB + 6 - t > 2.0 and aB - t < 42.0:
                    kk = 0
                    for q in range(13):
                        T = aB - 6.0 + q - t
                        if T > 1.5 and aB - 6.0 + q <= T_END:
                            ctf2[kk] = T; kk += 1
                    dv_fan(a, E2, t, ctf2, cdv2, kk)
                    bv = -1e18; bq = -1
                    mean = (c_x[b, e, 2] + c_x[b, e, 3] + c_x[b, e, 4]) / 3
                    imb = lbalf * (abs(c_x[b, e, 2] - mean) + abs(c_x[b, e, 3] - mean) + abs(c_x[b, e, 4] - mean))
                    for q in range(kk):
                        d = cdv2[q] * 1e-4
                        if fl - d < 0.0: continue
                        sh = t + ctf2[q] - aB
                        v = g - lf * d - ltB * sh - quadB * sh * sh - imb
                        if v > bv: bv = v; bq = q
                    if bq >= 0 and (nf < nfin or bv > fmin):
                        if nf < nfin:
                            w = nf; nf += 1
                        else:
                            w = np.argmin(fin_v[:nf])
                        fin_v[w] = bv; fin_node[w] = nd; fin_a[w] = t + ctf2[bq]
                        if nf == nfin: fmin = fin_v[:nf].min()
                s = int(t * 0.5 + 0.5)
                if s >= NS: continue
                kk = 0
                for c in range(KC):
                    j = tj[s, i, c]
                    if j < 0 or blocked[j] or used[j] == stamp: continue
                    T = tt[s, i, c] * 0.25
                    if t + T > T_END: T = T_END - t
                    if T < 1.0: continue
                    cand[kk] = j; ctf[kk] = T; kk += 1
                if kk == 0: continue
                gather(uel, cand, kk, E)
                dv_fan(a, E, t, ctf, cdv, kk)
                for c in range(kk):
                    d = cdv[c] * 1e-4
                    f2 = fl - d
                    if f2 < 0.0: continue
                    j = cand[c]; arr = t + ctf[c]; M = umass[j]; ty = umat[j]
                    g2 = g - lf * d
                    if ty == 3:
                        q = min(M, 1.0 - f2); f2 += q; g2 += gainv[j] * (q / M)
                    else:
                        q = M; g2 += gainv[j]
                    dep = arr + 30 * q
                    m0 = c_x[b, e, 2] + (q if ty == 0 else 0.0); m1 = c_x[b, e, 3] + (q if ty == 1 else 0.0); m2 = c_x[b, e, 4] + (q if ty == 2 else 0.0)
                    if end_mode and dep > T_END - 45:
                        # candidate end of mission: unused propellant is worthless
                        mean = (m0 + m1 + m2) / 3
                        v = g2 - lf * f2 - lbal * (abs(m0 - mean) + abs(m1 - mean) + abs(m2 - mean))
                        if nf < nfin or v > fmin:
                            if nn < maxn and ty < 3:
                                nodes_i[nn] = j; nodes_p[nn] = nd; nodes_a[nn] = arr; nodes_t[nn] = dep; nn += 1
                                if nf < nfin:
                                    w = nf; nf += 1
                                else:
                                    w = np.argmin(fin_v[:nf])
                                fin_v[w] = v; fin_node[w] = nn - 1; fin_a[w] = arr
                                if nf == nfin: fmin = fin_v[:nf].min()
                    x = dep * 0.5
                    k = int(x)
                    if k > hs1 or dep > t_stop: continue
                    k -= hs0
                    s1 = int(H[j, k, 2])
                    h0 = H[j, k, 1] if (s1 >= 0 and (used[s1] == stamp or s1 == j)) else H[j, k, 0]
                    if k + hs0 + 1 <= hs1:
                        s1 = int(H[j, k+1, 2])
                        h1 = H[j, k+1, 1] if (s1 >= 0 and (used[s1] == stamp or s1 == j)) else H[j, k+1, 0]
                        if h1 > -1e8 and h0 > -1e8: h0 += (x - int(x)) * (h1 - h0)
                    if h0 < -1e8: continue
                    v = g2 + h0
                    if lbal > 0:
                        mean = (m0 + m1 + m2) / 3
                        v -= lbal * (dep / T_END) ** 2 * (abs(m0 - mean) + abs(m1 - mean) + abs(m2 - mean))
                    if noise > 0: v += noise * np.random.normal()
                    bb = int(dep - tref) % RB
                    if v <= thr[bb]: continue
                    w = cnt[bb]
                    if w == CAP:
                        for r in range(w): sc[r] = c_x[bb, r, 6]
                        # (sc is refilled for bucket b below, so only use tmp-safe data here)
                        th = kth_largest(sc, w, W, tmp)
                        thr[bb] = th
                        z = 0
                        for r in range(w):
                            if c_x[bb, r, 6] >= th and z < W:
                                if z != r:
                                    c_i[bb, z] = c_i[bb, r]; c_p[bb, z] = c_p[bb, r]
                                    for u in range(8): c_x[bb, z, u] = c_x[bb, r, u]
                                z += 1
                        cnt[bb] = z; w = z
                        for r in range(n): sc[r] = c_x[b, r, 6]
                        if v <= th: continue
                    c_i[bb, w] = j; c_p[bb, w] = nd
                    c_x[bb, w, 0] = dep - tref; c_x[bb, w, 1] = f2; c_x[bb, w, 2] = m0; c_x[bb, w, 3] = m1; c_x[bb, w, 4] = m2
                    c_x[bb, w, 5] = g2; c_x[bb, w, 6] = v; c_x[bb, w, 7] = arr - tref
                    cnt[bb] = w + 1
            for e in range(n): percnt[c_i[b, e]] = 0
        cnt[b] = 0; thr[b] = NEG
        day += 1
    return nn, nf


@njit(cache=True)
def backtrack(nodes_i, nodes_p, nodes_a, nodes_t, nd, oi, oa, ot):
    n = 0
    while nd >= 0:
        oi[n] = nodes_i[nd]; oa[n] = nodes_a[nd]; ot[n] = nodes_t[nd]; n += 1
        nd = nodes_p[nd]
    for k in range(n // 2):
        e = n - 1 - k
        oi[k], oi[e] = oi[e], oi[k]; oa[k], oa[e] = oa[e], oa[k]; ot[k], ot[e] = ot[e], ot[k]
    return n
