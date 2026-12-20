"""Archive / logging helpers. Every complete tour is scored with the official ESA code."""
import sys, os, time, io, contextlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'official'))
os.environ.setdefault('MPLBACKEND', 'Agg')
import trappist_tour_udp as OFF
REF = np.array([2500., 4000.])
T0F = os.path.join(HERE, 'log', 'opt_start')

def opt_start():
    if not os.path.exists(T0F):
        with open(T0F, 'w') as f: f.write(repr(time.time()))
    return float(open(T0F).read())

class Logger:
    """appends one CSV row per officially evaluated solution (one part-file per process)"""
    def __init__(self, stage):
        self.t0 = opt_start(); self.stage = stage
        self.f = open(os.path.join(HERE, 'log', f'part_{os.getpid()}.csv'), 'a')
    def evaluate(self, x, s, stage=None):
        full = [float(v) for v in x] + [float(int(v)) for v in s]
        with contextlib.redirect_stdout(io.StringIO()):
            f = OFF.udp.fitness(full)
        if len(f) != 4: f = (1e10, 1e5, 0, 1e17)
        dv, T, eq, iq = (float(v) for v in f)
        lb, ub = OFF.udp.get_bounds()
        inb = all(l <= v <= u for l, v, u in zip(lb, full, ub))
        ok = inb and eq == 0 and iq <= 0
        score = -(2500 - dv) * (4000 - T) if ok and dv < 2500 and T < 4000 else 0.0
        self.f.write(f'{time.time()-self.t0:.3f},{stage or self.stage},{dv!r},{T!r},{int(eq)},{iq!r},{int(ok)},{score!r},'
                     + ' '.join(repr(v) for v in full) + '\n')
        return dv, T, ok
    def flush(self): self.f.flush()

def pareto(D, T):
    """indices of the non-dominated points sorted by D"""
    o = np.lexsort((T, D)); keep = []; bt = np.inf
    for i in o:
        if T[i] < bt: keep.append(i); bt = T[i]
    return np.array(keep, dtype=int)

def hv(D, T):
    i = pareto(D, T); D = D[i]; T = T[i]
    m = (D < 2500) & (T < 4000); D = D[m]; T = T[m]
    if len(D) == 0: return 0.
    return float(np.sum((np.append(D[1:], 2500.) - D) * (4000. - T)))

def best_subset(D, T, k=100):
    """exact DP: choose <=k points of a 2-D front maximising the hypervolume"""
    i = pareto(D, T); i = i[(D[i] < 2500) & (T[i] < 4000)]
    d = D[i]; t = T[i]; n = len(i)
    if n <= k: return i
    d2 = np.append(d, 2500.)
    # f[c][j]: best hv of points chosen among j.. with j chosen, c points left
    f = (2500. - d) * (4000. - t); nxt = []
    for c in range(1, k):
        g = np.empty(n); nx = np.empty(n, int)
        for j in range(n):
            base = (2500. - d[j]) * (4000. - t[j]); g[j] = base; nx[j] = -1
            if j < n - 1:
                v = (d[j+1:] - d[j]) * (4000. - t[j]) + f[j+1:]
                m = int(np.argmax(v))
                if v[m] > base: g[j] = v[m]; nx[j] = j + 1 + m
        f = g; nxt.append(nx)
    j = int(np.argmax(f)); out = [j]
    for c in range(k - 2, -1, -1):
        j = nxt[c][j]
        if j < 0: break
        out.append(j)
    return i[np.array(out)]

def load_runs(pattern='*.npz'):
    import glob
    X = []; S = []; D = []; T = []
    for fn in sorted(glob.glob(os.path.join(HERE, 'runs', pattern))):
        try: z = np.load(fn)
        except Exception: continue
        if len(z['D']): X.append(z['X']); S.append(z['S']); D.append(z['D']); T.append(z['T'])
    return np.concatenate(X), np.concatenate(S), np.concatenate(D), np.concatenate(T)
