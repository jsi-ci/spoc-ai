"""Hypervolume-driven refinement.
 spread : trace the local trade-off arc of every near-front tour (several weights)
 hvopt  : coordinate ascent on the hypervolume of the best 100-point subset"""
import sys, time, glob, multiprocessing as mp, numpy as np
from common import *

def front_gap(D, T, Df, Tf):
    """time distance of points to the staircase front"""
    k = np.searchsorted(Df, D, side='right') - 1
    return np.where(k >= 0, T - Tf[np.maximum(k, 0)], -1.)

def _spread(a):
    from lm import lm_opt
    global LG
    try: LG
    except NameError: LG = Logger('spread')
    X, S, lams, stage = a; out = []
    for x, s in zip(X, S):
        s = np.ascontiguousarray(s, dtype=np.int64); y = x.copy()
        for lam in lams:
            f, T, D, vi, ve = lm_opt(y, s, 7, lam, 1., 0., 80, .3, 1e-4)
            if vi > 0 or not np.all(np.isfinite(y)): y = x.copy(); continue
            f, T, D, vi, ve = lm_opt(y, s, 7, lam, 1., 0., 60, .03, 1e-5)
            if vi > 0 or not np.all(np.isfinite(y)): y = x.copy(); continue
            d, t, ok = LG.evaluate(y, s, stage)
            if ok: out.append((y.copy(), s.copy(), d, t))
    LG.flush()
    return out

def save(name, rows):
    if rows:
        np.savez(os.path.join(HERE, 'runs', name), X=np.array([r[0] for r in rows]), S=np.array([r[1] for r in rows]),
                 D=np.array([r[2] for r in rows]), T=np.array([r[3] for r in rows]))

def uniq(X, S, D, T, rd=.5, rt=.02):
    seen = set(); k = []
    for i in np.argsort(T + .1 * D):
        q = (tuple(S[i]), round(D[i] / rd), round(T[i] / rt))
        if q in seen: continue
        seen.add(q); k.append(i)
    return np.array(k)

def spread(tag, gap=6., lams=(.06, .1, .16, .3, .8), pattern='*.npz', stage='spread', pool=None):
    X, S, D, T = load_runs(); f = pareto(D, T); Df, Tf = D[f], T[f]
    X, S, D, T = load_runs(pattern)
    k = np.where((front_gap(D, T, Df, Tf) < gap) & (D < 2560))[0]; k = k[uniq(X[k], S[k], D[k], T[k])]
    print('spread on', len(k), 'tours', flush=True)
    jobs = [(X[q], S[q], lams, stage) for q in np.array_split(k, max(2, len(k) // 40))]
    own = pool is None
    if own: pool = mp.get_context('spawn').Pool()
    rows = [r for o in pool.imap_unordered(_spread, jobs) for r in o]
    if own: pool.close()
    save(tag, rows)
    X, S, D, T = load_runs(); i = best_subset(D, T, 100)
    print(time.strftime('%H:%M:%S'), 'after spread', tag, 'HV all %.1f best100 %.1f' % (hv(D, T), hv(D[i], T[i])), flush=True)

def _hvpt(a):
    """optimise one front point for its own hypervolume contribution"""
    from lm import lm_opt
    from polish import polish
    global LG
    try: LG
    except NameError: LG = Logger('hvopt')
    x, s, wD, wT = a; s = np.ascontiguousarray(s, dtype=np.int64)
    lam = wD / wT; out = []
    y = x.copy(); lm_opt(y, s, 7, lam, 1., 0., 150, .03, 1e-6)
    cands = [y]
    for z0, tol in ((x, 1.), (y, 1.), (y, 10.)):
        d, t, v, z = polish(z0, s, lam, 1., free_tol=tol, maxiter=200, ftol=1e-8)
        if v <= 0 and np.all(np.isfinite(z)): cands.append(z)
    for z in cands:
        d, t, ok = LG.evaluate(z, s, 'hvopt')
        if ok: out.append((z, s, d, t))
    LG.flush()
    return out

def hvopt(tag, rounds=4, pool=None):
    own = pool is None
    if own: pool = mp.get_context('spawn').Pool()
    for r in range(rounds):
        X, S, D, T = load_runs(); i = best_subset(D, T, 100); h0 = hv(D[i], T[i])
        d = D[i]; t = T[i]; n = len(i)
        wT = np.append(d[1:], 2500.) - d; wD = np.append(4000., t[:-1]) - t
        wD[0] = 4000 - t[0]
        jobs = [(X[k], S[k], float(wD[j]), float(wT[j])) for j, k in enumerate(i)]
        rows = [q for o in pool.imap_unordered(_hvpt, jobs) for q in o]
        save(f'{tag}_r{r}', rows)
        X, S, D, T = load_runs(); i = best_subset(D, T, 100); h1 = hv(D[i], T[i])
        print(time.strftime('%H:%M:%S'), f'hvopt round {r}: {h0:.1f} -> {h1:.1f}', flush=True)
        if h1 - h0 < 1: break
    if own: pool.close()

