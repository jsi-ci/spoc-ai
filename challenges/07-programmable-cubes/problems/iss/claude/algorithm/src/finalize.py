"""Verify the best solutions with the official UDP and assemble the per-problem CSV logs.

usage: python3 finalize.py   (run from src/)
"""
import csv, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from official_eval import official_fitness

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PROBLEMS = {'ISS': 6000, 'JWST': 30000, 'Enterprise': 100000}
RAW_COLS = ['elapsed_s', 'method', 'rng_seed', 'lns_cut', 'w_nbr', 'slack', 'temp', 'w_unlock', 'w_far', 'lam',
            'alpha', 'window', 'use_entry', 'run_complete', 'recoveries', 'moves_generated', 'moves_kept',
            'correct_cubes', 'chromosome_fnv64', 'score']


def load_chrom(fn):
    return [int(v) for v in open(fn).read().split()]


def build_log(prob):
    """Merge all raw campaign logs for a problem into one CSV with evaluation numbers.

    Each campaign log stores elapsed time relative to that campaign's start; campaigns are
    listed in order of their start time with a campaign column."""
    out = os.path.join(ROOT, 'deliverables', f'{prob}_evaluations.csv')
    rows = []
    for k, fn in enumerate(sorted(glob.glob(os.path.join(ROOT, 'logs', f'{prob}_raw*.csv')))):
        camp = os.path.basename(fn).replace('.csv', '')
        for r in csv.reader(open(fn)):
            if len(r) != len(RAW_COLS):
                continue
            rows.append([camp] + r)
    stage = os.path.join(ROOT, 'logs', f'{prob}_stage2.csv')
    if os.path.exists(stage):
        for r in csv.reader(open(stage)):
            # elapsed_s, method[, params], moves, correct, score
            if len(r) == 6: r = [r[0], r[1] + ' ' + r[2]] + r[3:]
            el, meth, mv, cr, sc = r
            rows.append(['stage2_postprocessing', el, meth] + [''] * 13 + [mv, mv, cr, '', sc])
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['evaluation', 'campaign'] + RAW_COLS)
        for i, r in enumerate(rows, 1):
            w.writerow([i] + r)
    return out, len(rows)


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'deliverables'), exist_ok=True)
    summary = {}
    for prob, Lmax in PROBLEMS.items():
        fn = os.path.join(ROOT, 'solutions', f'{prob}_final.txt')
        if not os.path.exists(fn):
            print(prob, 'no final solution'); continue
        x = load_chrom(fn)
        fit, _ = official_fitness(prob, x)
        moves = x.index(-1) // 2 if -1 in x else len(x) // 2
        full = x[:2 * moves] + [-1] * (2 * Lmax + 1 - 2 * moves)
        json.dump({'problem': prob.lower(), 'moves': moves, 'official_fitness': fit, 'decisionVector': full},
                  open(os.path.join(ROOT, 'deliverables', f'{prob}_solution.json'), 'w'))
        log, n = build_log(prob)
        summary[prob] = {'official_fitness': fit, 'moves': moves, 'log': log, 'evaluations': n}
        print(f'{prob}: official fitness {fit:.6f}, moves {moves}, evaluations logged {n}')
    json.dump(summary, open(os.path.join(ROOT, 'deliverables', 'summary.json'), 'w'), indent=1)
