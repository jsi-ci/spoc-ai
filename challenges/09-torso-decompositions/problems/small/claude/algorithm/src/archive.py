"""Persistent archive (best order per width), evaluation log and 20-point selection."""
import csv, fcntl, json, os, time
import numpy as np
from torso_core import load_graph, profile_of_order

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILES = {'small': 'easy.gr', 'medium': 'medium.gr', 'large': 'hard.gr'}
WMAX = {'small': 40, 'medium': 501, 'large': 501}
HEADER = ['eval_id', 'problem', 'elapsed_s', 'method', 'parameters_json', 'solution_ref', 'move_evaluations',
          'target_width', 'target_t', 'single_solution_front_score', 'archive_score_after', 'new_best_widths']


def graph(problem):
    return load_graph(os.path.join(ROOT, 'official_eval/data/spoc3/torso', FILES[problem]))


def select(best_t, n, k=20):
    """Choose <=k widths minimising the lost area; returns (hypervolume, widths)."""
    W = len(best_t)
    t = np.minimum.accumulate(best_t).astype(np.int64)
    cand = [w for w in range(W) if t[w] < n and (w == 0 or t[w] < t[w - 1])]
    m = len(cand)
    INF = 1 << 60
    # f[j][i]: minimal loss of the strip [0, cand[i]) with j points used, cand[i] being the next chosen
    f = np.full((k + 1, m), INF, dtype=np.int64)
    bk = np.zeros((k + 1, m), dtype=np.int64)
    cw = np.array(cand)
    ct = t[cw]
    f[1] = n * cw
    for j in range(2, k + 1):
        for i in range(1, m):
            v = f[j - 1][:i] + ct[:i] * (cw[i] - cw[:i])
            a = int(np.argmin(v))
            f[j][i] = v[a]
            bk[j][i] = a
    tot = f + ct[None, :] * (n - cw)[None, :]
    tot[f >= INF] = INF
    j, i = np.unravel_index(np.argmin(tot), tot.shape)
    loss = int(tot[j, i])
    out = []
    while j >= 1:
        out.append(int(cw[i]))
        i = bk[j][i]
        j -= 1
    return n * n - loss, out[::-1]


class Archive:
    def __init__(self, problem, start_time=None):
        self.p = problem
        self.n, self.adj = graph(problem)
        self.W = WMAX[problem]
        self.dir = os.path.join(ROOT, 'runs', problem)
        os.makedirs(self.dir, exist_ok=True)
        self.lockf = open(os.path.join(self.dir, 'lock'), 'a')
        self.log = os.path.join(self.dir, 'evaluations.csv')
        t0f = os.path.join(self.dir, 't0.txt')
        with self:
            if not os.path.exists(t0f):
                open(t0f, 'w').write(repr(time.time()))
            if not os.path.exists(self.log):
                csv.writer(open(self.log, 'w', newline='')).writerow(HEADER)
            if not os.path.exists(self._f()):
                self._save(np.full(self.W, self.n, np.int64), np.zeros((self.W, self.n), np.int16), 0)
        self.t0 = float(open(t0f).read())

    def _f(self):
        return os.path.join(self.dir, 'archive.npz')

    def _save(self, t, o, c):
        tmp = os.path.join(self.dir, f'tmp{os.getpid()}.npz')
        np.savez_compressed(tmp, t=t, o=o, c=c)
        os.replace(tmp, self._f())

    def __enter__(self):
        fcntl.flock(self.lockf, fcntl.LOCK_EX)

    def __exit__(self, *a):
        fcntl.flock(self.lockf, fcntl.LOCK_UN)

    def load(self):
        z = np.load(self._f())
        return z['t'], z['o'], int(z['c'])

    def submit(self, order, method, params, moves=0, target=None):
        """Evaluate an order for every width, merge into the archive, log one CSV row."""
        order = np.asarray(order, np.int64)
        prof, md, par, d = profile_of_order(self.adj, order, self.W)
        assert md <= 500
        single = select(prof, self.n)[0]
        with self:
            t, o, c = self.load()
            c += 1
            imp = np.where(prof < t)[0]
            if len(imp):
                t[imp] = prof[imp]
                o[imp] = order.astype(np.int16)
            hv, ws = select(t, self.n)
            self._save(t, o, c)
            ref = f'{self.p}-{c:06d}'
            np.savez_compressed(os.path.join(self.dir, 'sol_' + ref + '.npz'), order=order.astype(np.int16))
            with open(self.log, 'a', newline='') as fh:
                csv.writer(fh).writerow([c, self.p, f'{time.time() - self.t0:.3f}', method, json.dumps(params), ref, moves,
                                         '' if target is None else target, '' if target is None else int(prof[target]),
                                         -single, -hv, len(imp)])
        return prof, hv, ws, len(imp)
