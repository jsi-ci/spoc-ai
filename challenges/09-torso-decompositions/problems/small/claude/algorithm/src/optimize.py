"""General optimiser driver: python optimize.py <problem> <seconds> <seed>

Randomised portfolio around the weighted elimination-tree annealer (wsa.py):
  global : all (about 20) currently selected widths at once, from a fresh or archived tree
  focus  : one target width w, with neighbouring widths as guidance, from an archived tree
Every result is evaluated for all widths, merged into the archive and logged (runs/<problem>/evaluations.csv).
"""
import sys, time
import numpy as np
from archive import Archive, select
from common import *
from wsa import Quotient, run_w

problem, seconds, seed0 = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
pglob = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
pband = float(sys.argv[6]) if len(sys.argv) > 6 else 0.4
A = Archive(problem); n = A.n; Q = Quotient(A.adj)
rs = np.random.default_rng(seed0); tend = time.time() + seconds


def jitter_widths(ws):
    out = sorted(set(int(np.clip(w + rs.integers(-3, 4), 1, A.W - 1)) for w in ws))
    return out


def fresh():
    s = int(rs.integers(1 << 30))
    o = greedy_order(A.adj, s, 0); A.submit(o, 'min-degree', {'seed': s})
    b = reroot(A, o, 80, s); A.submit(b, 'reroot-MCS', {'roots': 80, 'seed': s})
    return b


if A.load()[2] == 0:
    fresh()
while time.time() < tend:
    t, o, c = A.load(); hv, ws = select(t, n)
    sd = int(rs.integers(1 << 30))
    if rs.random() < pband:
        # band: a few adjacent selected widths, hotter start than focus, any archived (or fresh) tree
        L = int(rs.integers(2, 8)); k0 = int(rs.integers(0, max(1, len(ws) - L + 1))); band = ws[k0:k0 + L]
        lam_b = np.diff(np.append(ws, ws[-1] + 20)).astype(float)[k0:k0 + L]
        hi = [x for x in ws[k0 + L:k0 + L + 3]]; lo = [x for x in ws[max(0, k0 - 1):k0]]
        lev = lo + band + hi
        lam = np.array([lam_b.mean() * .3] * len(lo) + list(lam_b) + [lam_b.mean() * .25] * len(hi)); lam /= lam_b.mean()
        tw = np.array([0.] * len(lo) + list(lam_b / lam_b.mean()) + [0.] * len(hi))
        ii = int(np.clip(k0 + rs.integers(-1, L + 1), 0, len(ws) - 1))
        b = fresh() if rs.random() < .15 else o[ws[ii]].astype(np.int64)
        T0 = float(np.exp(rs.uniform(np.log(.4), np.log(7)))); T1 = float(rs.choice([.05, .1]))
        R = run_w(A, Q, b, lev, lam, float(rs.choice([0, .005, .01, .02])), T0, min(T1, T0 / 2),
                  scale * rs.choice([1e7, 3e7, 6e7], p=[.35, .4, .25]), sd, .1, int(rs.choice([50, 100, 300])),
                  'wSA-band', tw=tw, extra={'band': band, 'init_width': int(ws[ii])})
        if R is None:
            continue
        od, prof, h2, w2, ni, r = R
        tag = f'B {band[0]}-{band[-1]}'
    elif rs.random() < pglob:
        lev = ws if rs.random() < .5 else jitter_widths(ws)
        k = int(rs.integers(0, len(ws)))
        b = fresh() if rs.random() < .4 else o[ws[k]].astype(np.int64)
        lam = np.diff(np.append(lev, lev[-1] + 20)).astype(float); lam /= lam.mean()
        T0 = float(np.exp(rs.uniform(np.log(1), np.log(12)))); T1 = float(rs.choice([.05, .1, .3]))
        R = run_w(A, Q, b, lev, lam, float(rs.choice([0, .01, .02, .05])), T0, T1,
                                        scale * rs.choice([2e7, 5e7, 1e8], p=[.4, .4, .2]), sd, .1, int(rs.choice([50, 100, 300])),
                                        'wSA-global')
        if R is None:
            continue
        od, prof, h2, w2, ni, r = R
        tag = 'G'
    else:
        k = int(rs.integers(0, len(ws))); w = ws[k]
        # expected gain is larger where the curve is steep or the strip is wide
        if rs.random() < .35:
            w = int(np.clip(w - rs.integers(1, 6), 1, A.W - 1))
        i0 = int(np.clip(k + rs.choice([0, 0, 0, -1, 1]), 0, len(ws) - 1))
        b = o[ws[i0]].astype(np.int64)
        mode = int(rs.integers(0, 3))
        if mode == 0:
            off = [-4, -2, 0, 2, 4, 8, 14]; la = [.1, .3, 1, .4, .3, .2, .15]
        elif mode == 1:
            off = [0, 1, 3, 6, 12, 20, 30]; la = [1, .4, .3, .2, .15, .1, .1]
        else:
            off = [x - w for x in ws if x != w] + [0]
            off.sort(); la = [1.0 if x == 0 else max(.03, .5 * np.exp(-abs(x) / 25.)) for x in off]
        P = [(w + x, l) for x, l in zip(off, la) if 1 <= w + x < A.W]
        lev = [x for x, _ in P]; lam = np.array([l for _, l in P]); tw = np.array([1.0 if x == w else 0.0 for x in lev])
        T0 = float(np.exp(rs.uniform(np.log(.15), np.log(5)))); T1 = float(rs.choice([.03, .08, .15]))
        R = run_w(A, Q, b, lev, lam, float(rs.choice([0, .003, .01, .03])), T0, min(T1, T0 / 2),
                                        scale * rs.choice([1e7, 3e7, 6e7], p=[.45, .4, .15]), sd, .1, int(rs.choice([50, 100, 300])),
                                        'wSA-focus', target=w, tw=tw, extra={'mode': mode, 'init_width': int(ws[i0])})
        if R is None:
            continue
        od, prof, h2, w2, ni, r = R
        tag = f'F{mode} w={w}: {t[w]}->{prof[w]}'
    if h2 > hv:
        print(f'{time.time()-A.t0:7.0f}s hv={h2} (+{h2-hv}) T0={T0:.2f} it={r[3]:.1e} {tag}', flush=True)
t, o, c = A.load(); hv, ws = select(t, n); print('END', hv, [(w, int(t[w])) for w in ws], flush=True)
