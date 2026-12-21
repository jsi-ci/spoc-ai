"""Core numerics for the torso-decomposition optimiser (pure Python + Numba).

State = elimination tree (etree) of a vertex elimination order.
  Np[v]  : bitset of higher neighbours of v in the filled graph (= N_G(subtree(v)))
  d[v]   : |Np[v]|  = out-degree the official evaluator sees for v
For a width w the best threshold obtainable from the tree is
  t(w) = #{u : some ancestor-or-self a of u has d[a] > w}
because exactly those vertices have to be placed in front of the torso.
"""
import numpy as np
import numba as nb
from numba import types
from numba.extending import intrinsic
from numba.core import cgutils


@intrinsic
def popc(typingctx, x):
    def codegen(context, builder, sig, args):
        return builder.ctpop(args[0])
    return types.uint64(types.uint64), codegen


ONE = np.uint64(1)
SIX = np.uint64(6)
M63 = np.uint64(63)


def load_graph(path):
    e = np.loadtxt(path, dtype=np.int64)
    n = int(e.max()) + 1
    W = (n + 63) // 64
    adj = np.zeros((n, W), dtype=np.uint64)
    for a, b in e:
        if a != b:
            adj[a, b >> 6] |= np.uint64(1) << np.uint64(b & 63)
            adj[b, a >> 6] |= np.uint64(1) << np.uint64(a & 63)
    return n, adj


@nb.njit(inline='always')
def tb(row, i):
    return (row[i >> 6] >> np.uint64(i & 63)) & ONE


@nb.njit(inline='always')
def sb(row, i):
    row[i >> 6] |= ONE << np.uint64(i & 63)


@nb.njit(inline='always')
def cb(row, i):
    row[i >> 6] &= ~(ONE << np.uint64(i & 63))


@nb.njit(cache=True)
def degrees_of_order(adj, order):
    """Fast re-implementation of the official elimination loop: d_i for each step."""
    n, W = adj.shape
    g = adj.copy()
    out = np.zeros(n, np.int32)
    for i in range(n):
        v = order[i]
        c = 0
        for k in range(W):
            c += popc(g[v, k])
        out[i] = c
        for k in range(W):
            x = g[v, k]
            while x != 0:
                b = popc((x & (~x + ONE)) - ONE)
                u = (k << 6) + np.int64(b)
                x &= x - ONE
                for j in range(W):
                    g[u, j] |= g[v, j]
                cb(g[u], u)
                cb(g[u], v)
    return out


@nb.njit(cache=True)
def greedy_order(adj, seed, mode):
    """Min-degree (mode 0) / min-fill (mode 1) order with random tie-breaking."""
    np.random.seed(seed)
    n, W = adj.shape
    g = adj.copy()
    alive = np.ones(n, np.uint8)
    deg = np.zeros(n, np.int64)
    for v in range(n):
        for k in range(W):
            deg[v] += popc(g[v, k])
    order = np.zeros(n, np.int64)
    for i in range(n):
        best = -1
        bs = 1e18
        for v in range(n):
            if alive[v]:
                if mode == 0:
                    s = deg[v] + 0.5 * np.random.random()
                else:
                    # fill = missing pairs among neighbours
                    miss = 0
                    for k in range(W):
                        x = g[v, k]
                        while x != 0:
                            u = (k << 6) + np.int64(popc((x & (~x + ONE)) - ONE))
                            x &= x - ONE
                            c = 0
                            for j in range(W):
                                c += popc(g[v, j] & ~g[u, j])
                            miss += c - 1
                    s = miss + 0.5 * np.random.random()
                if s < bs:
                    bs = s
                    best = v
        v = best
        order[i] = v
        alive[v] = 0
        for k in range(W):
            x = g[v, k]
            while x != 0:
                u = (k << 6) + np.int64(popc((x & (~x + ONE)) - ONE))
                x &= x - ONE
                c = 0
                for j in range(W):
                    g[u, j] |= g[v, j]
                cb(g[u], u)
                cb(g[u], v)
                for j in range(W):
                    c += popc(g[u, j])
                deg[u] = c
    return order


@nb.njit(cache=True)
def build(adj, order, Np, d, par, fc, nx, pv, size):
    """Symbolic factorisation: fills Np, d and the etree links for an order."""
    n, W = adj.shape
    pos = np.zeros(n, np.int64)
    for i in range(n):
        pos[order[i]] = i
    fc[:] = -1
    nx[:] = -1
    pv[:] = -1
    par[:] = -1
    for i in range(n):
        v = order[i]
        size[v] = 1
        for k in range(W):
            Np[v, k] = adj[v, k]
        c = fc[v]
        while c >= 0:
            size[v] += size[c]
            for k in range(W):
                Np[v, k] |= Np[c, k]
            c = nx[c]
        # keep only later vertices
        cnt = 0
        mp = n
        p = -1
        for k in range(W):
            x = Np[v, k]
            while x != 0:
                u = (k << 6) + np.int64(popc((x & (~x + ONE)) - ONE))
                x &= x - ONE
                if pos[u] <= i:
                    cb(Np[v], u)
                else:
                    cnt += 1
                    if pos[u] < mp:
                        mp = pos[u]
                        p = u
        d[v] = cnt
        par[v] = p
        if p >= 0:
            nx[v] = fc[p]
            if fc[p] >= 0:
                pv[fc[p]] = v
            fc[p] = v


@nb.njit(cache=True)
def init_levels(par, fc, nx, d, size, lev, s, cs, order):
    n = len(par)
    K = len(lev)
    cs[:] = 0
    for i in range(n):
        v = order[i]
        p = par[v]
        for k in range(K):
            s[v, k] = size[v] if d[v] > lev[k] else cs[v, k]
            if p >= 0:
                cs[p, k] += s[v, k]


@nb.njit(cache=True)
def order_from_parent(par, d, w):
    """Permutation (S first, then torso; children before parents) and threshold t for width w."""
    n = len(par)
    nch = np.zeros(n, np.int64)
    root = -1
    for v in range(n):
        if par[v] >= 0:
            nch[par[v]] += 1
        else:
            root = v
    topo = np.zeros(n, np.int64)
    h = 0
    for v in range(n):
        if nch[v] == 0:
            topo[h] = v
            h += 1
    i = 0
    while i < h:
        p = par[topo[i]]
        i += 1
        if p >= 0:
            nch[p] -= 1
            if nch[p] == 0:
                topo[h] = p
                h += 1
    M = np.zeros(n, np.int64)
    for i in range(n - 1, -1, -1):
        v = topo[i]
        M[v] = d[v]
        if par[v] >= 0 and M[par[v]] > M[v]:
            M[v] = M[par[v]]
    out = np.zeros(n, np.int64)
    t = 0
    for i in range(n):
        if M[topo[i]] > w:
            out[t] = topo[i]
            t += 1
    j = t
    for i in range(n):
        if M[topo[i]] <= w:
            out[j] = topo[i]
            j += 1
    return out, t, M


@nb.njit(inline='always')
def rng(st):
    x = st[0]
    x ^= x >> np.uint64(12)
    x ^= x << np.uint64(25)
    x ^= x >> np.uint64(27)
    st[0] = x
    return x * np.uint64(2685821657736338717)


@nb.njit(cache=True, fastmath=True)
def sa(adj, order, lev, lam, kt, T0, T1, iters, seed, maxd, pjump, jmax):
    """Simulated annealing over elimination trees by etree rotations.

    lev/lam : width levels and their weights in the cost  sum_k lam_k * t(lev_k)
    kt      : index of the target level (best solution tracked on it, cost breaks ties)
    """
    n, W = adj.shape
    K = len(lev)
    Np = np.zeros((n, W), np.uint64)
    d = np.zeros(n, np.int32)
    par = np.zeros(n, np.int32)
    fc = np.zeros(n, np.int32)
    nx = np.zeros(n, np.int32)
    pv = np.zeros(n, np.int32)
    size = np.zeros(n, np.int32)
    s = np.zeros((n, K), np.int32)
    cs = np.zeros((n, K), np.int32)
    build(adj, order, Np, d, par, fc, nx, pv, size)
    init_levels(par, fc, nx, d, size, lev, s, cs, order)
    root = order[n - 1]
    st = np.array([np.uint64(seed * 7919 + 88172645463325252)], np.uint64)
    for _ in range(20):
        rng(st)
    C = 0.0
    for k in range(K):
        C += lam[k] * s[root, k]
    bestC = C
    bestt = s[root, kt]
    bestpar = par.copy()
    bestd = d.copy()
    acc = np.zeros(W, np.uint64)
    q = np.zeros(W, np.uint64)
    mv = np.zeros(n, np.int32)
    msum = np.zeros(K, np.int32)
    spn = np.zeros(K, np.int32)
    svn = np.zeros(K, np.int32)
    dl = np.zeros(K, np.int32)
    jn_v = np.zeros(jmax + 1, np.int32)
    nacc = 0
    nrot = 0
    T = T0
    alpha = (T1 / T0) ** (1.0 / max(1.0, iters / 1024.0))
    it = 0
    while it < iters:
        if (it & 1023) == 0 and it > 0:
            T *= alpha
        it += 1
        r = rng(st)
        v = np.int64((r >> np.uint64(33)) % np.uint64(n))
        if par[v] < 0:
            continue
        jl = 1
        if pjump > 0.0:
            u1 = np.float64(rng(st) >> np.uint64(11)) * 1.1102230246251565e-16
            if u1 < pjump:
                # heavy-tailed jump length
                u2 = np.float64(rng(st) >> np.uint64(11)) * 1.1102230246251565e-16
                jl = 1 + np.int64(np.exp(u2 * np.log(jmax * 1.0)))
                if jl > jmax:
                    jl = jmax
        # perform up to jl rotations of v above its parent; Metropolis on the total
        tot = 0.0
        done = 0
        ok = True
        while done < jl:
            p = np.int64(par[v])
            if p < 0:
                break
            nrot += 1
            # moved children of v (adjacent to p in the filled graph)
            nm = 0
            szm = 0
            for k in range(K):
                msum[k] = 0
            Npp = Np[p]
            Ap = adj[p]
            for k in range(W):
                q[k] = Npp[k] & ~Ap[k]
            c = np.int64(fc[v])
            while c >= 0:
                if tb(Np[c], p):
                    mv[nm] = c
                    nm += 1
                    szm += size[c]
                    for k in range(K):
                        msum[k] += s[c, k]
                    Nc = Np[c]
                    for k in range(W):
                        q[k] &= ~Nc[k]
                c = np.int64(nx[c])
            anyq = np.uint64(0)
            for k in range(W):
                anyq |= q[k]
            c = np.int64(fc[p])
            while c >= 0 and anyq != 0:
                if c != v:
                    anyq = np.uint64(0)
                    Nc = Np[c]
                    for k in range(W):
                        q[k] &= ~Nc[k]
                        anyq |= q[k]
                c = np.int64(nx[c])
            dp = 1
            for k in range(W):
                acc[k] = Npp[k] & ~q[k]
                dp += popc(acc[k])
            sb(acc, v)
            if dp > maxd:
                ok = False
                break
            szv = size[p]
            szp = size[p] - size[v] + szm
            dpo = d[p]
            nz = False
            for k in range(K):
                a = cs[p, k] - s[v, k] + msum[k]
                spk = szp if dp > lev[k] else a
                b = cs[v, k] - msum[k] + spk
                svk = szv if dpo > lev[k] else b
                spn[k] = spk
                svn[k] = svk
                dl[k] = svk - s[p, k]
                if dl[k] != 0:
                    nz = True
            g = np.int64(par[p])
            delta = 0.0
            if nz:
                M = 0
                a = g
                while a >= 0:
                    if d[a] > M:
                        M = d[a]
                    a = np.int64(par[a])
                for k in range(K):
                    if M <= lev[k]:
                        delta += lam[k] * dl[k]
            if jl == 1 and delta > 0:
                u1 = np.float64(rng(st) >> np.uint64(11)) * 1.1102230246251565e-16
                if u1 >= np.exp(-delta / T):
                    ok = False
                    break
            # commit
            tot += delta
            for k in range(K):
                cs[p, k] += msum[k] - s[v, k]
                cs[v, k] += spn[k] - msum[k]
                s[p, k] = spn[k]
                s[v, k] = svn[k]
            size[v] = szv
            size[p] = szp
            for k in range(W):
                Np[v, k] = Npp[k]
                Np[p, k] = acc[k]
            d[v] = dpo
            d[p] = dp
            # unlink v from p
            a = np.int64(pv[v]); b = np.int64(nx[v])
            if a >= 0:
                nx[a] = b
            else:
                fc[p] = b
            if b >= 0:
                pv[b] = a
            # replace p by v in g's list
            a = np.int64(pv[p]); b = np.int64(nx[p])
            pv[v] = a
            nx[v] = b
            par[v] = g
            if a >= 0:
                nx[a] = v
            elif g >= 0:
                fc[g] = v
            if b >= 0:
                pv[b] = v
            if g < 0:
                root = v
            # moved children go to p
            for i in range(nm):
                c = np.int64(mv[i])
                a = np.int64(pv[c]); b = np.int64(nx[c])
                if a >= 0:
                    nx[a] = b
                else:
                    fc[v] = b
                if b >= 0:
                    pv[b] = a
                par[c] = p
                pv[c] = -1
                nx[c] = fc[p]
                if fc[p] >= 0:
                    pv[fc[p]] = c
                fc[p] = c
            # p becomes child of v
            par[p] = v
            pv[p] = -1
            nx[p] = fc[v]
            if fc[v] >= 0:
                pv[fc[v]] = p
            fc[v] = p
            if nz:
                a = g
                while a >= 0:
                    anyd = False
                    for k in range(K):
                        if dl[k] != 0:
                            cs[a, k] += dl[k]
                            if d[a] > lev[k]:
                                dl[k] = 0
                            else:
                                s[a, k] += dl[k]
                                anyd = True
                    if not anyd:
                        break
                    a = np.int64(par[a])
            jn_v[done] = p
            done += 1
        C += tot
        if jl > 1:
            rej = not ok
            if ok and tot > 0:
                u1 = np.float64(rng(st) >> np.uint64(11)) * 1.1102230246251565e-16
                rej = u1 >= np.exp(-tot / T)
            if rej and done > 0:
                # undo: rotate the overtaken vertices back above v, last one first
                for i in range(done - 1, -1, -1):
                    rot_commit(adj, Np, d, par, fc, nx, pv, size, s, cs, lev, np.int64(jn_v[i]), mv)
                C -= tot
                done = 0
                if par[jn_v[0]] < 0:
                    root = jn_v[0]
                a = v
                while par[a] >= 0:
                    a = np.int64(par[a])
                root = a
        if done > 0:
            nacc += 1
            tc = s[root, kt]
            if tc < bestt or (tc == bestt and C < bestC - 1e-9):
                bestt = tc
                bestC = C
                bestpar[:] = par
                bestd[:] = d
    return bestpar, bestd, bestt, bestC, C, nacc, nrot


@nb.njit(cache=True)
def rot_commit(adj, Np, d, par, fc, nx, pv, size, s, cs, lev, v, mv):
    """Unconditional rotation of v above its parent, with full bookkeeping."""
    n, W = adj.shape
    K = len(lev)
    p = np.int64(par[v])
    g = np.int64(par[p])
    acc = np.zeros(W, np.uint64)
    for k in range(W):
        acc[k] = adj[p, k]
    c = np.int64(fc[p])
    while c >= 0:
        if c != v:
            for k in range(W):
                acc[k] |= Np[c, k]
        c = np.int64(nx[c])
    nm = 0
    szm = 0
    msum = np.zeros(K, np.int32)
    c = np.int64(fc[v])
    while c >= 0:
        if tb(Np[c], p):
            mv[nm] = c
            nm += 1
            szm += size[c]
            for k in range(K):
                msum[k] += s[c, k]
            for k in range(W):
                acc[k] |= Np[c, k]
        c = np.int64(nx[c])
    dp = 1
    for k in range(W):
        acc[k] &= Np[p, k]
        dp += popc(acc[k])
    sb(acc, v)
    szv = size[p]
    szp = size[p] - size[v] + szm
    dpo = d[p]
    dl = np.zeros(K, np.int32)
    for k in range(K):
        cp = cs[p, k] - s[v, k] + msum[k]
        sp = szp if dp > lev[k] else cp
        cv = cs[v, k] - msum[k] + sp
        sv = szv if dpo > lev[k] else cv
        dl[k] = sv - s[p, k]
        cs[p, k] = cp
        cs[v, k] = cv
        s[p, k] = sp
        s[v, k] = sv
    size[v] = szv
    size[p] = szp
    for k in range(W):
        Np[v, k] = Np[p, k]
        Np[p, k] = acc[k]
    d[v] = dpo
    d[p] = dp
    a = np.int64(pv[v]); b = np.int64(nx[v])
    if a >= 0:
        nx[a] = b
    else:
        fc[p] = b
    if b >= 0:
        pv[b] = a
    a = np.int64(pv[p]); b = np.int64(nx[p])
    pv[v] = a
    nx[v] = b
    par[v] = g
    if a >= 0:
        nx[a] = v
    elif g >= 0:
        fc[g] = v
    if b >= 0:
        pv[b] = v
    for i in range(nm):
        c = np.int64(mv[i])
        a = np.int64(pv[c]); b = np.int64(nx[c])
        if a >= 0:
            nx[a] = b
        else:
            fc[v] = b
        if b >= 0:
            pv[b] = a
        par[c] = p
        pv[c] = -1
        nx[c] = fc[p]
        if fc[p] >= 0:
            pv[fc[p]] = c
        fc[p] = c
    par[p] = v
    pv[p] = -1
    nx[p] = fc[v]
    if fc[v] >= 0:
        pv[fc[v]] = p
    fc[v] = p
    a = g
    while a >= 0:
        anyd = False
        for k in range(K):
            if dl[k] != 0:
                cs[a, k] += dl[k]
                if d[a] > lev[k]:
                    dl[k] = 0
                else:
                    s[a, k] += dl[k]
                    anyd = True
        if not anyd:
            break
        a = np.int64(par[a])


@nb.njit(cache=True)
def filled_graph(adj, order):
    n, W = adj.shape
    Np = np.zeros((n, W), np.uint64)
    d = np.zeros(n, np.int32); par = np.zeros(n, np.int32); fc = np.zeros(n, np.int32)
    nx = np.zeros(n, np.int32); pv = np.zeros(n, np.int32); size = np.zeros(n, np.int32)
    build(adj, order, Np, d, par, fc, nx, pv, size)
    g = Np.copy()
    for v in range(n):
        for k in range(W):
            x = Np[v, k]
            while x != 0:
                u = (k << 6) + np.int64(popc((x & (~x + ONE)) - ONE))
                x &= x - ONE
                sb(g[u], v)
    return g


@nb.njit(cache=True)
def mcs_order(g, r, seed):
    """Perfect elimination order of the chordal graph g that ends in vertex r."""
    n, W = g.shape
    st = np.array([np.uint64(seed * 104729 + 88172645463325252)], np.uint64)
    cnt = np.zeros(n, np.int64)
    done = np.zeros(n, np.uint8)
    order = np.zeros(n, np.int64)
    cnt[r] = 1
    for i in range(n - 1, -1, -1):
        b = -1
        bc = -1
        off = np.int64((rng(st) >> np.uint64(33)) % np.uint64(n))
        for j in range(n):
            u = j + off
            if u >= n:
                u -= n
            if done[u] == 0 and cnt[u] > bc:
                bc = cnt[u]
                b = u
        done[b] = 1
        order[i] = b
        for k in range(W):
            x = g[b, k]
            while x != 0:
                u = (k << 6) + np.int64(popc((x & (~x + ONE)) - ONE))
                x &= x - ONE
                cnt[u] += 1
    return order


@nb.njit(cache=True)
def profile_of_order(adj, order, wmax):
    """t(w) for w = 0..wmax-1 obtainable from the etree of `order`, and max degree."""
    n, W = adj.shape
    Np = np.zeros((n, W), np.uint64)
    d = np.zeros(n, np.int32); par = np.zeros(n, np.int32); fc = np.zeros(n, np.int32)
    nx = np.zeros(n, np.int32); pv = np.zeros(n, np.int32); size = np.zeros(n, np.int32)
    build(adj, order, Np, d, par, fc, nx, pv, size)
    M = np.zeros(n, np.int64)
    h = np.zeros(wmax + 1, np.int64)
    md = 0
    for i in range(n - 1, -1, -1):
        v = order[i]
        M[v] = d[v]
        if d[v] > md:
            md = d[v]
        if par[v] >= 0 and M[par[v]] > M[v]:
            M[v] = M[par[v]]
        h[min(M[v], wmax)] += 1
    t = np.zeros(wmax, np.int64)
    c = 0
    for w in range(wmax - 1, -1, -1):
        c += h[w + 1]
        t[w] = c
    return t, md, par, d
