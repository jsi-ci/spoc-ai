import sys, os, subprocess, numpy as np
sys.path.insert(0, '/home/claude/spoc3/code')
from load_udp import load
import fasteval as fe
BASE = '/home/claude/spoc3'
def write_config(name, path=None):
    u = load(name); L = fe.build_L(u)
    path = path or f'{BASE}/work/{name}.cfg'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pairs = [(0, 1), (0, 2), (1, 2)]
    with open(path, 'w') as f:
        f.write(f'{u.n_sat} {u.grid_size}\n')
        for k in range(3):
            for r in range(3): f.write(' '.join('%.17g' % v for v in L[k][r]) + '\n')
        for (j, k) in pairs:
            Qi = np.linalg.inv(np.vstack([L[j], L[k]]))
            for r in range(6): f.write(' '.join('%.17g' % v for v in Qi[r]) + '\n')
        f.write(' '.join(['-1'] * 3 + ['-9.99999'] * 3) + '\n')
        f.write(' '.join(['1'] * 3 + ['9.99999'] * 3) + '\n')
    return path
def run_sa(name, seed, secs, T0, T1, lam, init='-', tag=''):
    cfg = write_config(name)
    out = f'{BASE}/work/{name}_{tag}s{seed}.txt'; trace = f'{BASE}/work/{name}_{tag}s{seed}_trace.csv'
    r = subprocess.run([f'{BASE}/code/sa', cfg, init, out, trace, str(seed), str(secs), str(T0), str(T1), str(lam)], capture_output=True, text=True)
    return out, trace, r.stderr.strip()
def check(name, out):
    u = load(name); S = np.loadtxt(out).reshape(u.n_sat, 6); x = fe.states_to_chrom(S)
    return u.fitness(x)[0], fe.epoch_scores(u, S)
if __name__ == '__main__':
    name, seed, secs, T0, T1, lam = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
    out, trace, err = run_sa(name, seed, secs, T0, T1, lam, tag='test_')
    print(err); f, es = check(name, out); print('official fitness', f, '\n', es, es.sum(1))
