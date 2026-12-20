"""Monotonic basin hopping around the points of the current front (LM as local optimiser)."""
from common import *
from lm import *

@njit(**NJ)
def mbh(x, seq, lam, nit, seed):
    np.random.seed(seed)
    best = x.copy(); f0, T, D, vi, ve = lm_opt(best, seq, 7, lam, 1., 0., 60, .3, 1e-3)
    fb = T + lam * D if vi <= 0 else 1e9
    if vi > 0: best = x.copy()
    n = 0
    for it in range(nit):
        y = best.copy(); s = seq.copy()
        m = np.random.random()
        if m < 0.25:                                   # move the burns
            for i in range(6):
                if np.random.random() < .5: y[5 + 4 * i] = 1e-3 + .95 * np.random.random() ** 2
        elif m < 0.6:                                  # jitter everything
            a = 10 ** np.random.uniform(-1.5, .3)
            for i in range(6):
                y[3 + 4 * i] += .15 * a * np.random.normal()
                y[4 + 4 * i] = min(100., max(1.1, y[4 + 4 * i] * math.exp(.15 * a * np.random.normal())))
                y[6 + 4 * i] = max(5., y[6 + 4 * i] + .25 * a * np.random.normal())
            y[0] += .003 * a * np.random.normal(); y[2] += .3 * a * np.random.normal()
        elif m < 0.85:                                 # shift one encounter by whole planet periods
            i = np.random.randint(0, 7); k = seq[i]
            d = (1. if np.random.random() < .5 else -1.) * PER[k] * (1 + np.random.randint(0, 2)) 
            if i == 0:
                y[2] += d; y[6] -= d
            elif i < 6:
                y[6 + 4 * (i - 1)] += d; y[6 + 4 * i] -= d
            else: y[26] += d
        else:                                          # swap two planets
            i = np.random.randint(1, 6); s[i], s[i + 1] = s[i + 1], s[i]
        bad = False
        for i in range(6):
            if y[6 + 4 * i] < 5.: bad = True
        if bad: continue
        f, T, D, vi, ve = lm_opt(y, s, 7, lam, 1., 0., 25, 1., 1e-2)
        if vi > 0 or not (T + lam * D < fb + 3): continue
        f, T, D, vi, ve = lm_opt(y, s, 7, lam, 1., 0., 60, .1, 1e-4)
        if vi <= 0 and T + lam * D < fb - 1e-4:
            fb = T + lam * D; best = y; seq = s; n += 1
    return best, seq, fb, n

def _job(a):
    global LG
    try: LG
    except NameError: LG = Logger('mbh')
    x, s, lam, nit, seed = a
    y, s2, f, n = mbh(x.copy(), np.ascontiguousarray(s, dtype=np.int64), lam, nit, seed)
    d, t, ok = LG.evaluate(y, s2, 'mbh'); LG.flush()
    return (y, s2, d, t) if ok else None, n

def stage(tag, nit=300, pool=None, seed=0, limit=None):
    from refine import save
    X, S, D, T = load_runs(); i = best_subset(D, T, 100); h0 = hv(D[i], T[i]); d = D[i]; t = T[i]
    wT = np.append(d[1:], 2500.) - d; wD = np.append(4000., t[:-1]) - t
    # smooth local slope of the front as scalarisation weight
    jobs = []
    for j, k in enumerate(i):
        a, b = max(0, j - 4), min(len(i) - 1, j + 4); lam = float(np.clip((t[a] - t[b]) / max(d[b] - d[a], 1e-3), .07, 5.))
        jobs.append((X[k], S[k], lam, nit, seed * 1000 + j))
    if limit: jobs = jobs[::limit]
    r = list(pool.imap_unordered(_job, jobs))
    save(tag, [q[0] for q in r if q[0]])
    X, S, D, T = load_runs(); i = best_subset(D, T, 100)
    print(time.strftime('%H:%M:%S'), f'mbh {tag}: {h0:.1f} -> {hv(D[i],T[i]):.1f}  improvements {sum(q[1] for q in r)}', flush=True)
def wide(tag, gap, nit, pool, seed=0, maxn=3000, per=None):
    """basin hopping from many diverse near-front tours (at most `per` per sequence and 8 m/s DV bin)"""
    from refine import save, front_gap
    X, S, D, T = load_runs(); i = best_subset(D, T, 100); h0 = hv(D[i], T[i]); Df, Tf = D[i], T[i]
    ds = np.linspace(0, 2500, 101); tf = Tf[np.maximum(np.searchsorted(Df, ds, side='right') - 1, 0)]
    lamg = np.array([np.clip((tf[max(0, q-6)] - tf[min(100, q+6)]) / (ds[min(100, q+6)] - ds[max(0, q-6)]), .07, 5.) for q in range(101)])
    g = front_gap(D, T, Df, Tf); k = np.where((g < gap) & (D < 2520))[0]; k = k[np.argsort(g[k])]
    seen = {}; sel = []
    for q in k:
        key = (tuple(S[q]), int(D[q] // 8), int(T[q] // 1.))
        if key in seen: continue
        seen[key] = 1; sel.append(q)
        if len(sel) >= maxn: break
    print('wide mbh from', len(sel), 'tours', flush=True)
    jobs = [(X[q], S[q], float(np.interp(D[q], ds, lamg)), nit, seed * 100000 + n) for n, q in enumerate(sel)]
    r = list(pool.imap_unordered(_job, jobs, chunksize=8)); save(tag, [q[0] for q in r if q[0]])
    X, S, D, T = load_runs(); i = best_subset(D, T, 100)
    print(time.strftime('%H:%M:%S'), f'wide mbh {tag}: {h0:.1f} -> {hv(D[i],T[i]):.1f}', flush=True)
