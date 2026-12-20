"""Crossover: prefix of tour A + suffix of tour B when both have visited the same planets and are at the same
planet at nearly the same epoch; the child is re-optimised with LM."""
from common import *
from lm import *
from mbh import mbh

@njit(**NJ)
def try_children(Y, SS, lam, fA):
    """returns best child"""
    fb = fA; bi = -1; bx = np.zeros(27); n = 0
    for q in range(len(Y)):
        y = Y[q].copy()
        f, T, D, vi, ve = lm_opt(y, SS[q], 7, lam, 1., 0., 20, 1., 2e-2)
        if vi > 0 or not (T + lam * D < fA + 2.5): continue
        f, T, D, vi, ve = lm_opt(y, SS[q], 7, lam, 1., 0., 60, .1, 1e-4)
        if vi <= 0 and T + lam * D < fb - 1e-3:
            fb = T + lam * D; bi = q; bx = y; n += 1
    return bx, bi, fb, n

def _job(a):
    global LG
    try: LG
    except NameError: LG = Logger('crossover')
    Y, SS, lam, fA, nit, seed = a
    x, bi, f, n = try_children(Y, SS, lam, fA)
    if bi < 0: return None
    s = SS[bi]
    if nit: x, s, f, _ = mbh(x, np.ascontiguousarray(s), lam, nit, seed)
    d, t, ok = LG.evaluate(x, s, 'crossover'); LG.flush()
    return (x, s, d, t) if ok else None

def stage(tag, gap, pool, maxA=1000, ncand=16, gapB=12., dt=.6, nit=40, seed=0):
    from refine import save, front_gap
    rng = np.random.default_rng(seed)
    X, S, D, T = load_runs(); i = best_subset(D, T, 100); h0 = hv(D[i], T[i]); Df, Tf = D[i], T[i]
    g = front_gap(D, T, Df, Tf); ok = (D < 2560) & (g < gapB); X, S, D, T, g = X[ok], S[ok], D[ok], T[ok], g[ok]
    ds = np.linspace(0, 2500, 101); tf = Tf[np.maximum(np.searchsorted(Df, ds, side='right') - 1, 0)]
    lamg = np.array([np.clip((tf[max(0, q-6)] - tf[min(100, q+6)]) / (ds[min(100, q+6)] - ds[max(0, q-6)]), .07, 5.) for q in range(101)])
    # arrival epochs
    tm = np.cumsum(np.concatenate([X[:, 2:3], X[:, 6::4]], axis=1), axis=1)
    idx = {}
    for q in range(len(X)):
        for k in range(1, 6):
            m = 0
            for p in S[q, :k + 1]: m |= 1 << int(p)
            idx.setdefault((m, int(S[q, k]), k, int(tm[q, k] // dt)), []).append(q)
    sel = []; seen = set()
    for q in np.argsort(g):
        key = (tuple(S[q]), int(D[q] // 8), int(T[q] // 1.))
        if key in seen: continue
        seen.add(key); sel.append(q)
        if len(sel) >= maxA or g[q] > gap: break
    jobs = []
    for n, q in enumerate(sel):
        Y = []; SS = []
        for k in range(1, 6):
            m = 0
            for p in S[q, :k + 1]: m |= 1 << int(p)
            b = int(tm[q, k] // dt); c = []
            for bb in (b - 1, b, b + 1): c += idx.get((m, int(S[q, k]), k, bb), [])
            # distinct suffixes only
            su = {}
            for r in c:
                key = (tuple(S[r, k:]), tuple(np.round(tm[r, k + 1:] - tm[r, k], 0)))
                if r != q and (key not in su or g[r] < g[su[key]]): su[key] = r
            own = (tuple(S[q, k:]), tuple(np.round(tm[q, k + 1:] - tm[q, k], 0))); su.pop(own, None)
            c = sorted(su.values(), key=lambda r: tm[r, 6] - tm[r, k])[:3 * ncand]
            c = list(rng.permutation(c))[:ncand]
            for r in c:
                y = X[q].copy(); y[3 + 4 * k:] = X[r][3 + 4 * k:]; Y.append(y); SS.append(S[r])
        if Y:
            lam = float(np.interp(D[q], ds, lamg))
            jobs.append((np.array(Y), np.array(SS, dtype=np.int64), lam, float(T[q] + lam * D[q]), nit, seed * 100000 + n))
    print('crossover:', len(jobs), 'parents,', sum(len(j[0]) for j in jobs), 'children', flush=True)
    r = [q for q in pool.imap_unordered(_job, jobs, chunksize=4) if q]
    save(tag, r); X, S, D, T = load_runs(); i = best_subset(D, T, 100)
    print(time.strftime('%H:%M:%S'), f'crossover {tag}: {h0:.1f} -> {hv(D[i],T[i]):.1f} ({len(r)} improved)', flush=True)
