#!/usr/bin/env python
"""SpOC-3 Interferometric Mission -- end-to-end solver.

Pipeline (per problem):
  1. load the unmodified official UDP (official/*.py, heyoka==3.2.0) and extract the
     state-transition matrices -> linear map  state(6) -> grid coordinates at the 3 epochs;
  2. write a config for the C engine (maps, pair inverses, "keep-5-of-9" move directions);
  3. run the C engine(s) (simulated annealing `sa3` or parallel tempering `sa4`) for several
     seeds in parallel; every run writes a trace CSV (new bests, samples, totals);
  4. take the best result, re-centre every satellite inside its grid cells with an LP
     (robust to floating-point differences), verify with the official fitness, and write
     the chromosome + an optimize.esa.int submission file (official helper; NOT submitted).

Examples
  python solve.py --problem tiny --method sa --seconds 10 --seeds 1
  python solve.py --problem dro  --method sa --seconds 120 --seeds 1 2 3 4 --T0 2 --T1 0.4 --lam 0.05
  python solve.py --problem halo --method pt --seconds 1200 --seeds 61 --Tmin 0.6 --Tmax 5 --nrep 12
"""
import argparse, os, sys, json, subprocess, itertools
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from load_udp import load, PROBLEM_IDS          # noqa: E402
import fasteval as fe                            # noqa: E402
import finalize as fz                            # noqa: E402

WORK = os.path.join(ROOT, 'work')
RESULTS = os.path.join(ROOT, 'results')


def compile_engines():
    for exe in ('sa3', 'sa4'):
        src, binp = os.path.join(HERE, exe + '.c'), os.path.join(HERE, exe)
        if not os.path.exists(binp) or os.path.getmtime(binp) < os.path.getmtime(src):
            subprocess.check_call(['gcc', '-O3', '-march=native', '-o', binp, src, '-lm'])


def move_directions(L, max_induced=3.0):
    """State-space directions that move one of the 9 epoch-coordinates while keeping 5 others fixed."""
    Lf = L.reshape(9, 6)
    dirs = []
    for idx in itertools.combinations(range(9), 6):
        A = Lf[list(idx)]
        if np.linalg.cond(A) > 1e8:
            continue
        Ai = np.linalg.inv(A)
        rest = [c for c in range(9) if c not in idx]
        for a in range(6):
            d = Ai[:, a]
            if np.max(np.abs(Lf[rest] @ d)) <= max_induced:
                e = Lf @ d
                if not any(np.allclose(e, Lf @ v, atol=1e-9) or np.allclose(e, -(Lf @ v), atol=1e-9) for v in dirs):
                    dirs.append(d)
    return np.array(dirs)


def write_config(name):
    u = load(name)
    L = fe.build_L(u)
    os.makedirs(WORK, exist_ok=True)
    path = os.path.join(WORK, f'{name}_v2.cfg')
    D = move_directions(L)
    with open(path, 'w') as f:
        f.write(f'{u.n_sat} {u.grid_size}\n')
        for k in range(3):
            for r in range(3):
                f.write(' '.join('%.17g' % v for v in L[k][r]) + '\n')
        for (j, k) in [(0, 1), (0, 2), (1, 2)]:
            Qi = np.linalg.inv(np.vstack([L[j], L[k]]))
            for r in range(6):
                f.write(' '.join('%.17g' % v for v in Qi[r]) + '\n')
        f.write(' '.join(['-1'] * 3 + ['-9.99999'] * 3) + '\n')
        f.write(' '.join(['1'] * 3 + ['9.99999'] * 3) + '\n')
        f.write(f'{len(D)}\n')
        for d in D:
            f.write(' '.join('%.17g' % v for v in d) + '\n')
    return path


def run_engine(name, seed, args, tag):
    cfg = os.path.join(WORK, f'{name}_v2.cfg')
    out = os.path.join(WORK, f'{name}_{tag}_s{seed}.txt')
    trace = os.path.join(WORK, f'{name}_{tag}_s{seed}_trace.csv')
    if args.method == 'sa':
        cmd = [os.path.join(HERE, 'sa3'), cfg, args.init or '-', out, trace, str(seed), str(args.seconds),
               str(args.T0), str(args.T1), str(args.lam), str(args.cycles), str(args.cycleT0 or args.T0)]
    else:
        cmd = [os.path.join(HERE, 'sa4'), cfg, args.init or '-', out, trace, str(seed), str(args.seconds),
               str(args.Tmin), str(args.Tmax), str(args.lam), str(args.nrep), str(args.sweep)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    best = int(r.stdout.strip().splitlines()[-1])
    print(r.stderr.strip(), flush=True)
    return best, out


def save_result(name, x, f):
    os.makedirs(RESULTS, exist_ok=True)
    sys.path.insert(0, os.path.join(ROOT, 'official'))
    from submission_helper import create_submission
    json.dump({'problem': PROBLEM_IDS[name], 'fitness': f, 'x': [float(v) for v in x]},
              open(os.path.join(RESULTS, f'{name}_best.json'), 'w'), indent=1)
    create_submission('spoc-3-interferometric-mission', PROBLEM_IDS[name], list(x),
                      os.path.join(RESULTS, f'submission_{PROBLEM_IDS[name]}.json'),
                      f'{name} orbital golomb', 'SA/PT on linearised (STM) model + LP re-centring')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--problem', choices=['tiny', 'dro', 'halo'], required=True)
    ap.add_argument('--method', choices=['sa', 'pt'], default='sa')
    ap.add_argument('--seconds', type=float, default=120)
    ap.add_argument('--seeds', type=int, nargs='+', default=[1])
    ap.add_argument('--workers', type=int, default=os.cpu_count())
    ap.add_argument('--init', default=None, help='optional start state file (N rows x 6)')
    ap.add_argument('--lam', type=float, default=0.05, help='>=0: min+lam*sum ; <0: soft-min with tau=-lam')
    ap.add_argument('--T0', type=float, default=6.0)
    ap.add_argument('--T1', type=float, default=0.3)
    ap.add_argument('--cycles', type=int, default=1)
    ap.add_argument('--cycleT0', type=float, default=None)
    ap.add_argument('--Tmin', type=float, default=0.5)
    ap.add_argument('--Tmax', type=float, default=5.0)
    ap.add_argument('--nrep', type=int, default=12)
    ap.add_argument('--sweep', type=int, default=2000)
    ap.add_argument('--tag', default='solve')
    ap.add_argument('--keep-best', action='store_true', help='only overwrite results/ if better than existing')
    args = ap.parse_args()

    compile_engines()
    write_config(args.problem)
    with ThreadPoolExecutor(max(1, min(args.workers, len(args.seeds)))) as ex:
        res = list(ex.map(lambda s: run_engine(args.problem, s, args, args.tag), args.seeds))
    best, out = max(res)
    u = load(args.problem)
    S = np.loadtxt(out).reshape(u.n_sat, 6)
    x, f, es, m = fz.finalize(args.problem, S, note=f'{args.tag}:{os.path.basename(out)}')
    prev = os.path.join(RESULTS, f'{args.problem}_best.json')
    if args.keep_best and os.path.exists(prev) and json.load(open(prev))['fitness'] <= f:
        print('existing result is at least as good; not overwritten')
    else:
        save_result(args.problem, x, f)
    print(f'{args.problem}: best min count {best}  official fitness {f:.9f}  per-epoch {es.sum(1)}')


if __name__ == '__main__':
    main()
