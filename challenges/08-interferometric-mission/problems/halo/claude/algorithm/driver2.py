import sys, os, subprocess, itertools, numpy as np
sys.path.insert(0, '/home/claude/spoc3/code')
from load_udp import load
import fasteval as fe
BASE = '/home/claude/spoc3'
def directions(name, max_induced=3.0):
    u = load(name); L = fe.build_L(u); Lf = L.reshape(9, 6)
    dirs = []
    for idx in itertools.combinations(range(9), 6):
        A = Lf[list(idx)]
        if np.linalg.cond(A) > 1e8: continue
        Ai = np.linalg.inv(A); rest = [c for c in range(9) if c not in idx]
        for a in range(6):
            d = Ai[:, a]; ind = Lf[rest] @ d
            if np.max(np.abs(ind)) <= max_induced: dirs.append(d)
    # dedupe (up to sign / scale-normalised direction with same coordinate effect)
    uniq = []
    for d in dirs:
        e = Lf @ d
        if not any(np.allclose(e, Lf @ v, atol=1e-9) or np.allclose(e, -(Lf @ v), atol=1e-9) for v in uniq):
            uniq.append(d)
    return np.array(uniq)
def write_config(name, max_induced=3.0):
    u = load(name); L = fe.build_L(u)
    path = f'{BASE}/work/{name}_v2.cfg'
    pairs = [(0, 1), (0, 2), (1, 2)]
    D = directions(name, max_induced)
    with open(path, 'w') as f:
        f.write(f'{u.n_sat} {u.grid_size}\n')
        for k in range(3):
            for r in range(3): f.write(' '.join('%.17g' % v for v in L[k][r]) + '\n')
        for (j, k) in pairs:
            Qi = np.linalg.inv(np.vstack([L[j], L[k]]))
            for r in range(6): f.write(' '.join('%.17g' % v for v in Qi[r]) + '\n')
        f.write(' '.join(['-1'] * 3 + ['-9.99999'] * 3) + '\n')
        f.write(' '.join(['1'] * 3 + ['9.99999'] * 3) + '\n')
        f.write(f'{len(D)}\n')
        for d in D: f.write(' '.join('%.17g' % v for v in d) + '\n')
    return path, len(D)
def run_sa(name, seed, secs, T0, T1, lam, init='-', tag='', probs=None, exe='sa2', extra=()):
    cfg = f'{BASE}/work/{name}_v2.cfg'
    if not os.path.exists(cfg): write_config(name)
    out = f'{BASE}/work/{name}_{tag}s{seed}.txt'; trace = f'{BASE}/work/{name}_{tag}s{seed}_trace.csv'
    env = dict(os.environ)
    if probs: env['SA_PROBS'] = probs
    r = subprocess.run([f'{BASE}/code/{exe}', cfg, init, out, trace, str(seed), str(secs), str(T0), str(T1), str(lam)] + [str(e) for e in extra], capture_output=True, text=True, env=env)
    return out, trace, r.stderr.strip()
if __name__ == '__main__':
    for n in ['tiny', 'dro', 'halo']:
        p, nd = write_config(n); print(n, 'directions', nd)
