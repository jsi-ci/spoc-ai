"""Robustify a solution and verify it with the official UDP.

For every satellite the 9 grid coordinates (3 epochs x 3 axes) define a polytope in the
6-D state space (cell boundaries + velocity bounds).  We re-centre the satellite inside
its polytope by maximising the minimum margin t (linear program), so that tiny
floating-point differences (other CPU / BLAS) cannot change any grid cell.
The resulting chromosome is evaluated with the unmodified official fitness function.
"""
import sys, json, numpy as np
from scipy.optimize import linprog
sys.path.insert(0, '/home/claude/spoc3/code')
from load_udp import load, PROBLEM_IDS
import fasteval as fe

VMAX = 10.0


def cell_interval(c, G):
    """p-interval (lo, hi) of cell index c, replicating (int)(p*G/2 + G//2) and the (-1,1) crop."""
    h = G // 2
    lo = (c - h) * 2.0 / G
    hi = (c + 1 - h) * 2.0 / G
    if c == 0:
        lo = -1.0
    return max(lo, -1.0), min(hi, 1.0)


def center_satellite(L, s, G):
    """Return a re-centred state with identical cells at all epochs and its margin."""
    A_ub, b_ub = [], []
    for k in range(3):
        p = L[k] @ s
        inside = np.all(np.abs(p) < 1)
        if inside:
            c = (p * G / 2 + G // 2).astype(int)
            for r in range(3):
                lo, hi = cell_interval(c[r], G)
                # lo + t <= L s   and   L s <= hi - t
                A_ub.append(np.r_[-L[k][r], 1.0]); b_ub.append(-lo)
                A_ub.append(np.r_[L[k][r], 1.0]); b_ub.append(hi)
        else:
            r = int(np.argmax(np.abs(p)))
            sg = np.sign(p[r])  # keep outside along the most violating axis: sg*L s >= 1 + t
            A_ub.append(np.r_[-sg * L[k][r], 1.0]); b_ub.append(-1.0)
    for j in range(3, 6):  # velocity bounds |dv| <= VMAX - t
        e = np.zeros(7); e[j] = 1; e[6] = 1; A_ub.append(e.copy()); b_ub.append(VMAX)
        e[j] = -1; A_ub.append(e); b_ub.append(VMAX)
    for j in range(3):  # |dr| < 1 (implied by epoch-0 cells, kept for safety)
        e = np.zeros(7); e[j] = 1; e[6] = 1; A_ub.append(e.copy()); b_ub.append(1.0)
        e[j] = -1; A_ub.append(e); b_ub.append(1.0)
    cobj = np.zeros(7); cobj[6] = -1
    bounds = [(None, None)] * 6 + [(None, 1.0)]
    res = linprog(cobj, A_ub=np.array(A_ub), b_ub=np.array(b_ub), bounds=bounds, method='highs')
    if res.status != 0:
        return s, None
    return res.x[:6], res.x[6]


def log_official(name, x, f, note=''):
    import time, os
    os.makedirs('/home/claude/spoc3/logs', exist_ok=True)
    with open('/home/claude/spoc3/logs/official_evals.jsonl', 'a') as fh:
        fh.write(json.dumps(dict(problem=name, time=time.time(), fitness=float(f), note=note, x=[float(v) for v in x])) + '\n')


def finalize(name, S, verbose=True, note=''):
    u = load(name)
    L = fe.build_L(u)
    G = u.grid_size
    before = fe.epoch_scores(u, S)
    S2 = S.copy()
    margins = []
    for i in range(len(S)):
        s_new, t = center_satellite(L, S[i], G)
        if t is not None and t > 0:
            S2[i] = s_new
            margins.append(t)
        else:
            margins.append(np.nan)
    after = fe.epoch_scores(u, S2)
    if not np.array_equal(before, after):  # safety: never accept a change of score
        S2 = S.copy()
        if verbose:
            print('WARNING: centring changed the per-plane counts; keeping original')
    x = fe.states_to_chrom(S2)
    lb, ub = map(np.array, u.get_bounds())
    assert np.all(x >= lb) and np.all(x <= ub), 'chromosome out of bounds'
    f_off = u.fitness(list(x))[0]
    log_official(name, x, f_off, note)
    if verbose:
        print(f'{name}: official fitness {f_off:.9f}; per-epoch sums {after.sum(1)}; min margin '
              f'{np.nanmin(margins):.3e} (cell width {2.0 / G:.4f}); satellites centred {np.sum(~np.isnan(margins))}/{len(S)}')
    return x, f_off, after, np.array(margins)


if __name__ == '__main__':
    name, path = sys.argv[1], sys.argv[2]
    u = load(name)
    S = np.loadtxt(path).reshape(u.n_sat, 6)
    x, f, es, m = finalize(name, S)
