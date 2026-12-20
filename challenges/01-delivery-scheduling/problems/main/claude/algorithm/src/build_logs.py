"""Merge all run records into the CSV logs.
usage: build_logs.py RUNS_DIR T0_EPOCH OUT_DIR
 solutions_log.csv   every complete schedule a run returned, re-scored with the official evaluator
 patterns_log.csv    every exact branch-and-price decision on a window pattern
 schedules_log.csv.gz every (order, cuts) candidate whose LP was solved by the outer search"""
import sys, os, glob, csv, json, gzip, subprocess, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import official_eval as oe
runs, t0, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; udp = oe.get_udp(); R = []
stage = {'cpsat': 'CP-SAT', 'pbp': 'branch-and-price', 'globalbp': 'branch-and-price', 'ebp': 'branch-and-price', 'bp': 'branch-and-price', 'bp_': 'branch-and-price'}
for f in sorted(glob.glob(runs + '/*.sol')):
    n = os.path.basename(f)[:-4]; st = next((v for k, v in stage.items() if n == k or (k == 'bp_' and n.startswith(k))), 'integer tempering')
    for l in open(f):
        q = l.split(); v, od, trip = oe.parse(l); el = float(q[4]); src = 'recorded'
        if el == 0: el = os.path.getmtime(f) - t0; src = 'file timestamp'
        x = oe.chromosome(udp, trip); fit = udp.fitness(x); R.append((el, src, st, n, q[2], q[1], od, x, trip, fit, v))
R.sort(key=lambda r: r[0]); best = 0
with open(out + '/solutions_log.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['evaluation', 'elapsed_s', 'elapsed_source', 'stage', 'run', 'seed', 'LP_bound_or_target', 'score_min_mass', 'official_fitness', 'eq1', 'eq2', 'ineq_gap', 'ineq_arrival', 'best_so_far', 'station_order', 'windows_T1i_T1f_to_T12f', 'assignment_asteroid:station:opportunity'])
    for i, (el, src, st, n, sd, lp, od, x, trip, fit, v) in enumerate(R, 1):
        assert abs(-fit[0] - v) < 2e-5 and fit[1] == fit[2] == fit[4] == 0 and fit[3] <= 0, (n, v, fit)
        best = max(best, v); w.writerow([i, f'{el:.3f}', src, st, n, sd, lp, f'{v:.6f}', f'{float(fit[0]):.6f}', fit[1], fit[2], f'{float(fit[3]):.4f}', int(fit[4]), f'{best:.6f}', '-'.join(map(str, od)), ' '.join(f'{q:.3f}' for q in x[:24]), ' '.join('%d:%d:%d' % t for t in trip)])
print('solutions', len(R), 'best', best)
D = sorted((json.loads(l) for f in glob.glob(runs + '/*.jsonl') for l in open(f)), key=lambda d: d['elapsed'])
with open(out + '/patterns_log.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['evaluation', 'elapsed_s', 'station_order', 'cut_times_ms', 'LP_bound', 'target', 'result', 'proof_complete', 'root_coverage_of_12', 'nodes', 'open_nodes', 'LPs', 'exact_pricing_rounds', 'seconds'])
    for i, d in enumerate(D, 1):
        k = d['key'].split(); w.writerow([i, d['elapsed'], '-'.join(k[:12]), ' '.join(k[12:]), d['lp'], d['z'], d['status'].rstrip('*'), 'yes' if d['status'] == 'ruled out' and 'soft' in d else 'no', d['root'][1] if d['root'] else '', d['nodes'], d['open'], d['lps'], d['exact'], d['sec']])
print('pattern decisions', len(D))
logs = sorted(glob.glob(runs + '/log_*.csv.gz')); cnt = {}
if logs:
    def safe(f):
        try:
            with gzip.open(f, 'rt') as h:
                for l in h:
                    if l.endswith('\n') and l.count(',') == 5: yield l
        except (EOFError, zlib.error): print('truncated log tail:', f)
    import heapq
    def keyed(f):
        for l in safe(f): a = l.index(','); b = l.index(',', a + 1); yield float(l[a + 1:b]), l[:a], l[b + 1:]
    sc = {'lp': 'LP value', 'ub': 'upper bound at rejection'}; n = 0
    with open(out + '/schedules_log.csv', 'w') as h:
        h.write('evaluation,elapsed_s,run,order_code,cut_times_ms,score,score_type\n')
        for el, run, rest in heapq.merge(*[keyed(f) for f in logs], key=lambda t: t[0]): n += 1; h.write(f'{n},{el:.4f},{run},{rest}')
    print('schedules', n)
