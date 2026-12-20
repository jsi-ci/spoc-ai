#!/usr/bin/env python3
"""End-to-end optimiser for ESA SpOC 2022 "Delivery Scheduling".

    python run.py                 # full run (about 2-3 h on 2 cores with the default budgets)
    python run.py --quick         # 5-10 min smoke test of every stage
    python run.py --verify-only   # re-score results/best_solution.json with the official evaluator

Needs Python >= 3.10, the packages in requirements.txt, and g++ (C++17) for the inner loops.
Everything is written to --out (default: out/). Nothing is ever submitted anywhere.
"""
import argparse, glob, json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(ROOT, 'src'); sys.path.insert(0, SRC)

def sh(cmd, log=None):
    f = open(log, 'a') if log else None
    return subprocess.Popen([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT if f else None, cwd=ROOT)

def wait(ps):
    for p in ps:
        if p.wait() != 0: raise SystemExit(f'stage failed: {p.args}')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='out'); ap.add_argument('--procs', type=int, default=os.cpu_count() or 2); ap.add_argument('--seed', type=int, default=41)
    ap.add_argument('--outer-seconds', type=float, default=1500); ap.add_argument('--scan-seconds', type=float, default=10, help='tempering time per window pattern')
    ap.add_argument('--bp-limit', type=float, default=250, help='branch-and-price limit per pattern [s]'); ap.add_argument('--max-patterns', type=int, default=400); ap.add_argument('--margin', type=float, default=0.015, help='keep patterns whose LP bound is within this of the best')
    ap.add_argument('--levels', type=int, default=4, help='number of target levels tried downwards'); ap.add_argument('--quick', action='store_true'); ap.add_argument('--verify-only', action='store_true'); a = ap.parse_args()
    import official_eval as oe
    if a.verify_only:
        x = json.load(open(os.path.join(ROOT, 'results', 'best_solution.json')))[0]['decisionVector']; udp = oe.get_udp(); udp.pretty(x); print('official fitness and constraints:', udp.fitness(x)); return
    if a.quick: a.outer_seconds, a.scan_seconds, a.bp_limit, a.max_patterns, a.levels = 60, 5, 30, 8, 2
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True); t0 = time.time(); T = lambda: f'[{time.time()-t0:7.0f}s]'; P = lambda *q: os.path.join(out, *q); timing = {}
    # 1. data and compiled kernels
    wait([sh([sys.executable, '-I', os.path.join(SRC, 'prep_data.py'), os.path.join(ROOT, 'official/data/spoc/scheduling/candidates.txt'), P('opps.txt')])])
    cc = ['g++', '-O3', '-march=native', '-ffast-math', '-std=c++17']
    wait([sh(cc + ['-o', P('outer_pt'), os.path.join(SRC, 'outer_pt.cpp'), '-lz']), sh(cc + ['-o', P('int_chain'), os.path.join(SRC, 'int_chain.cpp')]), sh(cc + ['-o', P('enum_modes'), os.path.join(SRC, 'enum_modes.cpp')]),
          sh(['g++', '-O3', '-march=native', '-std=c++17', '-o', P('reduce_pool'), os.path.join(SRC, 'reduce_pool.cpp')]), sh(['g++', '-O3', '-march=native', '-std=c++17', '-shared', '-fPIC', '-o', P('libpricer.so'), os.path.join(SRC, 'pricer.cpp')])])
    timing['compile'] = time.time() - t0; print(T(), 'kernels compiled', flush=True)
    # 2. outer search: parallel tempering over station order and cut times on the LP bound
    t = time.time(); wait([sh([P('outer_pt'), P('opps.txt'), a.seed + k, 10 + 2 * (k % 2), 0.005, 0.07 + 0.02 * (k % 2), a.outer_seconds, t0, P(f'log_pt{k}'), P('outer.txt')], P('outer.log')) for k in range(a.procs)])
    L = sorted((l.split() for l in open(P('outer.txt'))), key=lambda q: -float(q[0])); top = float(L[0][0]); timing['outer'] = time.time() - t; print(T(), 'best LP bound', top, 'order', L[0][1:13], flush=True)
    # 3. enumerate window patterns for every station order within the margin
    t = time.time(); seen = set(); refs = []
    for q in L:
        if float(q[0]) >= top - a.margin and tuple(q[1:13]) not in seen: seen.add(tuple(q[1:13])); refs.append(q)
    open(P('refs.txt'), 'w').writelines(' '.join(q) + '\n' for q in refs); pat = []
    for i in range(len(refs)):
        wait([sh([P('enum_modes'), P('opps.txt'), P('refs.txt'), i, 0.008, 2000, top - a.margin, 100000, P(f'modes_{i}.txt')], P('enum.log'))]); pat += open(P(f'modes_{i}.txt')).read().splitlines()
    pat = sorted(set(pat), reverse=True)[:a.max_patterns]; open(P('patterns.txt'), 'w').write('\n'.join(pat) + '\n'); print(T(), len(refs), 'orders,', len(pat), 'window patterns', flush=True)
    # 4. integer tempering on every pattern; harvest good single-station loads
    z = top - 0.0382  # initial target: typical integrality loss of this instance
    wait([sh([P('int_chain'), P('opps.txt'), P('patterns.txt'), a.seed + 100 + k, k, a.procs, len(pat), a.scan_seconds, 10, 0.0001, 0.003, 0.001, t0, P(f'scan{k}'), 0.01, 0, 5, 0, z - 0.0011 * (a.levels - 1), 40000, z], P('scan.log')) for k in range(a.procs)])
    sol = lambda: sorted((l for f in glob.glob(P('*.sol')) for l in open(f)), key=lambda l: -float(l.split()[0])); best = float(sol()[0].split()[0]); timing['scan'] = time.time() - t; print(T(), 'best integer after tempering', best, flush=True)
    # 5. exact branch-and-price per pattern: lower the target until something is found, then push above it
    t = time.time(); wait([sh([P('reduce_pool'), P('opps.txt'), max(best + 1e-6, z - 0.0011 * (a.levels - 1)), P('pool.cols'), 0] + [P(f'scan{k}.cols') for k in range(a.procs)], P('reduce.log'))])
    def sweep(z, tag):
        pools = [P('pool.cols')] + sorted(glob.glob(P('bp_*.cols')))
        wait([sh([sys.executable, os.path.join(SRC, 'pattern_bp.py'), '--opps', P('opps.txt'), '--lib', P('libpricer.so'), '--patterns', P('patterns.txt'), '--z', f'{z:.6f}', '--first', k, '--stride', a.procs, '--tl', 1e9, '--per', a.bp_limit, '--t0', t0, '--res', P(f'bp_{tag}_{k}.jsonl'), '--out', P(f'bp_{tag}_{k}.sol'), '--savepool', P(f'bp_{tag}_{k}.cols')] + pools, P('bp.log')) for k in range(a.procs)])
        r = [json.loads(l) for f in glob.glob(P(f'bp_{tag}_?.jsonl')) for l in open(f)]; n = sum(d['status'] == 'ruled out' for d in r); b = float(sol()[0].split()[0]); print(T(), f'target {z:.6f}: {n}/{len(r)} patterns ruled out, best integer {b:.6f}', flush=True); return b, n == len(r)
    for lv in range(a.levels):
        zt = z - 0.0011 * lv
        if zt <= best: break
        new, _ = sweep(zt, f'down{lv}')
        if new > best: best = new; break
    for up in range(1 if a.quick else 10):  # strict improvement until every pattern is ruled out
        new, closed = sweep(best + 1e-6, f'up{up}')
        if new <= best: break
        best = new
    timing['branch_and_price'] = time.time() - t
    # 6. official score and submission-format file (not submitted)
    udp = oe.get_udp(); v, od, trip = oe.parse(sol()[0]); x = oe.chromosome(udp, trip); udp.pretty(x); f = udp.fitness(x)
    sys.path.insert(0, os.path.join(ROOT, 'official')); from submission_helper import create_submission
    create_submission('spoc-delivery-scheduling', 'delivery-scheduling', x, P('best_solution.json'), 'delivery scheduling', 'local result')
    timing['total'] = time.time() - t0; json.dump({'fitness': [float(q) for q in f], 'timing_seconds': timing}, open(P('summary.json'), 'w'), indent=1); print(T(), 'official fitness', f, '\ntiming', {k: round(q, 1) for k, q in timing.items()})
if __name__ == '__main__': main()
