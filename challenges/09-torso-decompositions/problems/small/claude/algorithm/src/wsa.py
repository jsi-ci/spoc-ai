"""Weighted (twin-reduced) elimination-tree annealer (Python + Numba).

True twins (equal closed neighbourhoods) are merged into one node of weight c.  A node v of the
etree has WN(v) = weight of its higher neighbourhood and D(v) = WN(v)+c(v)-1, the largest degree
any of its members shows in the official evaluator.  For width w the number of vertices that
must be put in front of the torso from the subtree of v (all ancestors being fine) is
    s_w(v) = sum_children s_w(c)                       if D(v) <= w
           = size(v) - clip(w+1-WN(v), 0, c(v))        otherwise (class split at the boundary)
"""
import numpy as np
import numba as nb
from torso_core import popc, tb, sb, cb, ONE, rng

PAR, FC, NX, PV, WN, DD, SZ, CW = range(8)
U53 = 1.1102230246251565e-16


class Quotient:
    def __init__(self, adj):
        n, W = adj.shape
        A = adj.copy()
        for v in range(n):
            A[v, v >> 6] |= np.uint64(1) << np.uint64(v & 63)
        cl = {}
        for v in range(n):
            cl.setdefault(A[v].tobytes(), []).append(v)
        self.classes = sorted(cl.values(), key=lambda c: (-len(c), c[0]))
        m = len(self.classes)
        self.n, self.m = n, m
        self.c = np.array([len(c) for c in self.classes], np.int32)
        self.of = np.zeros(n, np.int64)
        for i, c in enumerate(self.classes):
            self.of[c] = i
        self.W = (m + 63) // 64
        self.adj = np.zeros((m, self.W), np.uint64)
        for i, c in enumerate(self.classes):
            r = adj[c[0]]
            for u in range(n):
                if (int(r[u >> 6]) >> (u & 63)) & 1 and self.of[u] != i:
                    j = int(self.of[u])
                    self.adj[i, j >> 6] |= np.uint64(1) << np.uint64(j & 63)
        nh = int((self.c > 1).sum())
        self.HW = (nh + 63) // 64
        P = max(1, int(self.c.max()).bit_length())
        self.mask = np.zeros((max(1, self.HW), P), np.uint64)
        for i in range(min(m, self.HW * 64)):
            for b in range(P):
                if (int(self.c[i]) >> b) & 1:
                    self.mask[i >> 6, b] |= np.uint64(1) << np.uint64(i & 63)

    def expand(self, qorder):
        out = []
        for q in qorder:
            out.extend(self.classes[q])
        return np.array(out, np.int64)

    def contract(self, order):
        """Quotient order from a vertex order. Each class is placed at its last (else first) member;
        returns None if merging the twins would break the degree cap of 500."""
        last, first = {}, {}
        for i, v in enumerate(order):
            c = int(self.of[v]); last[c] = i; first.setdefault(c, i)
        for pos in (last, first):
            q = np.array(sorted(pos, key=pos.get), np.int64)
            Np = np.zeros((self.m, self.W), np.uint64); I = np.zeros((self.m, 8), np.int32)
            wbuild(self.adj, self.c, self.mask, self.HW, q, Np, I, np.zeros((self.m, 2), np.int32), np.zeros(1, np.int32))
            if I[:, DD].max() <= 500:
                return q
        return None


@nb.njit(inline='always')
def wsum(row, mask, HW):
    W = row.shape[0]
    P = mask.shape[1]
    r = 0
    for k in range(HW):
        x = row[k]
        if x != 0:
            for b in range(P):
                r += np.int64(popc(x & mask[k, b])) << b
    for k in range(HW, W):
        r += np.int64(popc(row[k]))
    return r


@nb.njit(cache=True)
def wbuild(adj, cw, mask, HW, order, Np, I, S, lev):
    m, W = adj.shape
    K = len(lev)
    pos = np.zeros(m, np.int64)
    for i in range(m):
        pos[order[i]] = i
    I[:] = 0
    I[:, PAR] = -1; I[:, FC] = -1; I[:, NX] = -1; I[:, PV] = -1
    S[:] = 0
    for i in range(m):
        v = order[i]
        I[v, CW] = cw[v]
        sz = cw[v]
        for k in range(W):
            Np[v, k] = adj[v, k]
        c = I[v, FC]
        while c >= 0:
            sz += I[c, SZ]
            for k in range(W):
                Np[v, k] |= Np[c, k]
            c = I[c, NX]
        mp = m; p = -1
        for k in range(W):
            x = Np[v, k]
            while x != 0:
                u = (k << 6) + np.int64(popc((x & (~x + ONE)) - ONE))
                x &= x - ONE
                if pos[u] <= i:
                    cb(Np[v], u)
                elif pos[u] < mp:
                    mp = pos[u]; p = u
        wn = wsum(Np[v], mask, HW)
        I[v, WN] = wn; I[v, DD] = wn + cw[v] - 1; I[v, SZ] = sz; I[v, PAR] = p
        for k in range(K):
            if I[v, DD] > lev[k]:
                S[v, k] = sz - max(0, min(cw[v], lev[k] + 1 - wn))
            else:
                S[v, k] = S[v, K + k]
        if p >= 0:
            for k in range(K):
                S[p, K + k] += S[v, k]
            I[v, NX] = I[p, FC]
            if I[p, FC] >= 0:
                I[I[p, FC], PV] = v
            I[p, FC] = v


@nb.njit(inline='always')
def unlink(I, x, p):
    a = I[x, PV]; b = I[x, NX]
    if a >= 0:
        I[a, NX] = b
    elif p >= 0:
        I[p, FC] = b
    if b >= 0:
        I[b, PV] = a


@nb.njit(inline='always')
def link(I, x, p):
    h = I[p, FC]
    I[x, PAR] = p; I[x, PV] = -1; I[x, NX] = h
    if h >= 0:
        I[h, PV] = x
    I[p, FC] = x


@nb.njit
def rot(adj, Np, I, S, lev, lam, mask, HW, eps, maxd, v, force, thr, q, mv, tmp, Mh, prop):
    """Rotate v above its parent. Commits if force or delta <= thr. Returns (committed, delta).
    Mh >= 0 : known max D over the ancestors above the pair; prop=False leaves the change of the
    subtree counts in tmp[3] for the caller (lazy ancestor update during jumps)."""
    W = adj.shape[1]
    K = lev.shape[0]
    p = np.int64(I[v, PAR])
    msum = tmp[0]; spn = tmp[1]; svn = tmp[2]; dl = tmp[3]
    Npp = Np[p]; Ap = adj[p]; Iv = I[v]; Ip = I[p]; Sv = S[v]; Sp = S[p]
    anyq = np.uint64(0)
    for k in range(W):
        q[k] = Npp[k] & ~Ap[k]
        anyq |= q[k]
    for k in range(K):
        msum[k] = 0
    nm = 0; szm = 0
    c = np.int64(Iv[FC])
    while c >= 0:
        if tb(Np[c], p):
            mv[nm] = c; nm += 1
            szm += I[c, SZ]
            Sc = S[c]
            for k in range(K):
                msum[k] += Sc[k]
            Nc = Np[c]
            anyq = np.uint64(0)
            for k in range(W):
                q[k] &= ~Nc[k]
                anyq |= q[k]
        c = np.int64(I[c, NX])
    c = np.int64(Ip[FC])
    while c >= 0 and anyq != 0:
        if c != v:
            Nc = Np[c]
            anyq = np.uint64(0)
            for k in range(W):
                q[k] &= ~Nc[k]
                anyq |= q[k]
        c = np.int64(I[c, NX])
    cv = np.int64(Iv[CW]); cp = np.int64(Ip[CW])
    wnp = Ip[WN] + cv
    if anyq != 0:
        wnp -= wsum(q, mask, HW)
    dp = wnp + cp - 1
    wnv = np.int64(Ip[WN])
    dv = wnv + cv - 1
    if dp > maxd or dv > maxd:
        return False, 1e18
    szv = Ip[SZ]
    szp = Ip[SZ] - Iv[SZ] + szm
    nz = 0
    for k in range(K):
        L = lev[k]
        a = Sp[K + k] - Sv[k] + msum[k]
        spk = szp - max(0, min(cp, L + 1 - wnp)) if dp > L else a
        b = Sv[K + k] - msum[k] + spk
        svk = szv - max(0, min(cv, L + 1 - wnv)) if dv > L else b
        spn[k] = spk
        svn[k] = svk
        x = svk - Sp[k]
        dl[k] = x
        nz |= x
    g = np.int64(Ip[PAR])
    delta = eps * (dp + dv - Ip[DD] - Iv[DD])
    if nz != 0:
        M = Mh
        if Mh < 0:
            M = 0
            a = g
            top = lev[K - 1]
            while a >= 0:
                if I[a, DD] > M:
                    M = np.int64(I[a, DD])
                    if M > top:
                        break
                a = np.int64(I[a, PAR])
        for k in range(K):
            if M <= lev[k]:
                delta += lam[k] * dl[k]
    if not force and delta > thr:
        return False, delta
    for k in range(K):
        Sp[K + k] += msum[k] - Sv[k]
        Sv[K + k] += spn[k] - msum[k]
        Sp[k] = spn[k]
        Sv[k] = svn[k]
    Iv[SZ] = szv; Ip[SZ] = szp
    Iv[WN] = wnv; Iv[DD] = dv
    Ip[WN] = wnp; Ip[DD] = dp
    Nv = Np[v]
    for k in range(W):
        Nv[k] = Npp[k]
        Npp[k] &= ~q[k]
    sb(Npp, v)
    unlink(I, v, p)
    # v takes p's place below g
    a = I[p, PV]; b = I[p, NX]
    I[v, PV] = a; I[v, NX] = b; I[v, PAR] = g
    if a >= 0:
        I[a, NX] = v
    elif g >= 0:
        I[g, FC] = v
    if b >= 0:
        I[b, PV] = v
    for i in range(nm):
        c = np.int64(mv[i])
        unlink(I, c, v)
        link(I, c, p)
    link(I, p, v)
    if nz != 0 and prop:
        a = g
        while a >= 0:
            anyd = 0
            Sa = S[a]
            da = I[a, DD]
            for k in range(K):
                x = dl[k]
                Sa[K + k] += x
                if da > lev[k]:
                    x = 0
                Sa[k] += x
                dl[k] = x
                anyd |= x
            if anyd == 0:
                break
            a = np.int64(I[a, PAR])
    return True, delta


@nb.njit(inline='always')
def absorb(I, S, lev, a, pend):
    """Node a records the change `pend` of its child subtrees; pend becomes the change of a itself."""
    K = lev.shape[0]
    Sa = S[a]; da = I[a, DD]
    for k in range(K):
        x = pend[k]
        Sa[K + k] += x
        if da > lev[k]:
            x = 0
        Sa[k] += x
        pend[k] = x


@nb.njit
def propagate(I, S, lev, a, pend):
    K = lev.shape[0]
    while a >= 0:
        z = 0
        for k in range(K):
            z |= pend[k]
        if z == 0:
            return
        absorb(I, S, lev, a, pend)
        a = np.int64(I[a, PAR])


@nb.njit(cache=True)
def wsa(adj, cw, mask, HW, order, lev, lam, eps, T0, T1, iters, seed, maxd, pjump, jmax, tw_lam):
    """Annealing. Cost = sum_k lam_k t(lev_k) + eps*sum_v D(v); best tracked on sum_k tw_lam_k t(lev_k)."""
    m, W = adj.shape
    K = len(lev)
    Np = np.zeros((m, W), np.uint64)
    I = np.zeros((m, 8), np.int32)
    S = np.zeros((m, 2 * K), np.int32)
    wbuild(adj, cw, mask, HW, order, Np, I, S, lev)
    st = np.array([np.uint64(seed) * np.uint64(7919) + np.uint64(88172645463325252)], np.uint64)
    for _ in range(20):
        rng(st)
    q = np.zeros(W, np.uint64)
    mv = np.zeros(m, np.int32)
    tmp = np.zeros((4, K), np.int32)
    cum = np.zeros(jmax + 2, np.float64)
    pth = np.zeros(jmax + 2, np.int64)
    anc = np.zeros(m + 2, np.int64)
    Mab = np.zeros(jmax + 2, np.int64)
    DLS = np.zeros((jmax + 2, K), np.int32)
    pend = np.zeros(K, np.int32)
    pa = np.zeros(K, np.int32)
    root = 0
    while I[root, PAR] >= 0:
        root = np.int64(I[root, PAR])
    best = 0.0
    for k in range(K):
        best += tw_lam[k] * S[root, k]
    bpar = I[:, PAR].copy()
    cur = 0.0
    bcur = 0.0
    nrot = 0
    nacc = 0
    T = T0
    alpha = (T1 / T0) ** (1.0 / max(1.0, iters / 1024.0))
    lj = np.log(jmax * 1.0 + 1.0)
    hist = np.zeros(64, np.float64)
    hstep = max(1, iters // 64)
    for it in range(iters):
        if (it & 1023) == 0 and it > 0:
            T *= alpha
        if it % hstep == 0:
            h = 0.0
            for k in range(K):
                h += tw_lam[k] * S[root, k]
            hist[min(63, it // hstep)] = h
        v = np.int64((rng(st) >> np.uint64(33)) % np.uint64(m))
        r = np.float64(rng(st) >> np.uint64(11)) * U53
        changed = False
        if r >= pjump:
            if I[v, PAR] < 0:
                continue
            nrot += 1
            u = np.float64(rng(st) >> np.uint64(11)) * U53 + 1e-300
            ok, dlt = rot(adj, Np, I, S, lev, lam, mask, HW, eps, maxd, v, False, -T * np.log(u), q, mv, tmp, -1, True)
            if ok:
                cur += dlt
                nacc += 1
                changed = dlt != 0.0
                if I[v, PAR] < 0:
                    root = v
        else:
            up = (rng(st) >> np.uint64(40)) & ONE
            u = np.float64(rng(st) >> np.uint64(11)) * U53
            jl = np.int64(np.exp(u * lj)) + 1
            if jl > jmax:
                jl = jmax
            done = 0
            cum[0] = 0.0
            mn = 0.0
            for k in range(K):
                pend[k] = 0
            g0 = np.int64(I[v, PAR])
            failed = False
            if up == 1:
                # ancestors of v and the largest D strictly above each of them
                h = 0
                a = g0
                while a >= 0:
                    anc[h] = a; h += 1
                    a = np.int64(I[a, PAR])
                M = 0
                for i in range(h - 1, -1, -1):
                    if i < jmax + 2:
                        Mab[i] = M
                    if I[anc[i], DD] > M:
                        M = np.int64(I[anc[i], DD])
                if jl > h:
                    jl = h
                while done < jl:
                    p = anc[done]
                    if done > 0:
                        absorb(I, S, lev, p, pend)
                    nrot += 1
                    ok, dlt = rot(adj, Np, I, S, lev, lam, mask, HW, eps, maxd, v, True, 0.0, q, mv, tmp, Mab[done], False)
                    if not ok:
                        failed = done > 0
                        break
                    for k in range(K):
                        pend[k] += tmp[3, k]
                    done += 1
                    cum[done] = cum[done - 1] + dlt
                    if cum[done] < mn:
                        mn = cum[done]
                    if cum[done] > mn + 60.0 * T + 50.0:
                        break
            else:
                M = 0
                a = g0
                while a >= 0:
                    if I[a, DD] > M:
                        M = np.int64(I[a, DD])
                    a = np.int64(I[a, PAR])
                while done < jl:
                    c = np.int64(I[v, FC])
                    if c < 0:
                        break
                    x = c
                    if (rng(st) >> np.uint64(40)) & ONE:
                        while c >= 0:
                            if I[c, SZ] > I[x, SZ]:
                                x = c
                            c = np.int64(I[c, NX])
                    else:
                        j = 1
                        while c >= 0:
                            if (rng(st) >> np.uint64(33)) % np.uint64(j) == 0:
                                x = c
                            j += 1
                            c = np.int64(I[c, NX])
                    nrot += 1
                    ok, dlt = rot(adj, Np, I, S, lev, lam, mask, HW, eps, maxd, x, True, 0.0, q, mv, tmp, M, False)
                    if not ok:
                        break
                    if I[x, DD] > M:
                        M = np.int64(I[x, DD])
                    pth[done] = x
                    for k in range(K):
                        DLS[done, k] = tmp[3, k]
                    done += 1
                    cum[done] = cum[done - 1] + dlt
                    if cum[done] < mn:
                        mn = cum[done]
                    if cum[done] > mn + 60.0 * T + 50.0:
                        break
            if done > 0:
                # heat-bath choice of the stopping position
                z = 0.0
                for i in range(done + 1):
                    z += np.exp(-(cum[i] - mn) / T)
                u = np.float64(rng(st) >> np.uint64(11)) * U53 * z
                sel = 0
                for i in range(done + 1):
                    u -= np.exp(-(cum[i] - mn) / T)
                    if u <= 0:
                        sel = i
                        break
                if up == 1:
                    for i in range(done - 1, sel - 1, -1):
                        rot(adj, Np, I, S, lev, lam, mask, HW, eps, maxd, anc[i], True, 0.0, q, mv, tmp, 0, False)
                        for k in range(K):
                            DLS[i, k] = tmp[3, k]
                    for k in range(K):
                        pa[k] = 0
                    for i in range(sel, done):
                        absorb(I, S, lev, anc[i], pa)
                        for k in range(K):
                            pa[k] += DLS[i, k]
                    i = done
                    if failed:
                        absorb(I, S, lev, anc[i], pa)
                        i += 1
                    for k in range(K):
                        pa[k] += pend[k]
                    if i < h:
                        propagate(I, S, lev, anc[i], pa)
                else:
                    for i in range(done - 1, sel - 1, -1):
                        absorb(I, S, lev, pth[i], pend)
                        rot(adj, Np, I, S, lev, lam, mask, HW, eps, maxd, v, True, 0.0, q, mv, tmp, 0, False)
                        for k in range(K):
                            pend[k] += tmp[3, k] + DLS[i, k]
                    for i in range(sel - 1, -1, -1):
                        absorb(I, S, lev, pth[i], pend)
                        for k in range(K):
                            pend[k] += DLS[i, k]
                    propagate(I, S, lev, g0, pend)
                while I[root, PAR] >= 0:
                    root = np.int64(I[root, PAR])
                cur += cum[sel]
                if sel > 0:
                    nacc += 1
                    changed = cum[sel] != 0.0
        if changed:
            h = 0.0
            for k in range(K):
                h += tw_lam[k] * S[root, k]
            if h < best or (h == best and cur < bcur - 1e-9):
                best = h
                bcur = cur
                bpar[:] = I[:, PAR]
    return bpar, best, nacc, nrot, hist, I.copy(), S.copy(), cur


@nb.njit(cache=True)
def topo_from_par(par):
    m = len(par)
    nch = np.zeros(m, np.int64)
    for v in range(m):
        if par[v] >= 0:
            nch[par[v]] += 1
    out = np.zeros(m, np.int64)
    h = 0
    for v in range(m):
        if nch[v] == 0:
            out[h] = v; h += 1
    i = 0
    while i < h:
        p = par[out[i]]; i += 1
        if p >= 0:
            nch[p] -= 1
            if nch[p] == 0:
                out[h] = p; h += 1
    return out


def run_w(A, Q, order, lev, lam, eps, T0, T1, iters, seed, pj, jmax, method, target=None, tw=None, extra=None,
          final=False):
    lev = np.asarray(lev, np.int32); lam = np.asarray(lam, np.float64)
    twl = lam if tw is None else np.asarray(tw, np.float64)
    qo = Q.contract(order)
    if qo is None:
        return None
    r = wsa(Q.adj, Q.c, Q.mask, Q.HW, qo, lev, lam, float(eps), float(T0), float(T1), int(iters), int(seed), 500,
            float(pj), int(jmax), twl)
    od = Q.expand(topo_from_par(r[0]))
    P = dict(levels=[int(x) for x in lev], weights=[round(float(x), 4) for x in lam], eps=eps, T0=round(float(T0), 4),
             T1=round(float(T1), 5), iters=int(iters), seed=int(seed), pjump=pj, jmax=int(jmax))
    if extra:
        P.update(extra)
    prof, hv, ws, ni = A.submit(od, method, P, moves=int(r[3]), target=target)
    return od, prof, hv, ws, ni, r
