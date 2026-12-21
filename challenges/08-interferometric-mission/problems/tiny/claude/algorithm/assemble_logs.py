"""Assemble per-problem CSV logs of the optimisation campaign.

Sources
  * work/<problem>_*_trace.csv  : one file per SA/PT run, written by the C engines
      rows: init (full state), new_best (full state), sample (every ~2 s), cycle_restart, end
  * logs/official_evals.jsonl   : every call of the official UDP fitness made by finalize/verify
Columns of the output
  problem, run_id, eval_in_run, cumulative_eval (over all runs of the problem, runs ordered by start),
  elapsed_s_in_run, elapsed_s_since_campaign_start, temperature, current_min_count,
  best_min_count_in_run, score (= -best_min_count/1681 or /441), event, chromosome (6N values, x order)
"""
import os, glob, csv, json, re, sys
import numpy as np

BASE = '/home/claude/spoc3'
W = {'tiny': 21 * 21, 'dro': 41 * 41, 'halo': 41 * 41}
N = {'tiny': 5, 'dro': 40, 'halo': 40}
LOST_TRACE_TAGS = ('tune1',)  # concurrent jobs with identical file names overwrote these traces


def campaign_start():
    for line in open(f'{BASE}/phases.txt'):
        if line.startswith('impl_start'):
            return float(line.split()[1])
    raise RuntimeError


def read_trace(path):
    rows = []
    with open(path) as f:
        r = csv.reader(f)
        next(r, None)
        for row in r:
            if len(row) < 6:
                continue
            rows.append(row)
    return rows


def main():
    t_c = campaign_start()
    os.makedirs(f'{BASE}/logs', exist_ok=True)
    official = []
    if os.path.exists(f'{BASE}/logs/official_evals.jsonl'):
        official = [json.loads(l) for l in open(f'{BASE}/logs/official_evals.jsonl')]
    summary = {}
    run_summary = []
    for prob in ['tiny', 'dro', 'halo']:
        runs = []
        for path in glob.glob(f'{BASE}/work/{prob}_*_trace.csv'):
            run_id = os.path.basename(path)[len(prob) + 1:-len('_trace.csv')]
            if run_id.startswith(LOST_TRACE_TAGS):
                continue
            rows = read_trace(path)
            ends = [r for r in rows if r[5] == 'end']
            if not ends:
                continue
            end_el = float(ends[-1][1])
            t_start = os.path.getmtime(path) - end_el
            runs.append((t_start, run_id, rows))
        runs.sort()
        out_rows = []
        cum = 0
        for t_start, run_id, rows in runs:
            for r in rows:
                ev, el, T, cur, best, event = r[:6]
                state = r[6] if len(r) > 6 and event in ('new_best', 'init') else ''
                bm = int(best)
                out_rows.append([prob, run_id, int(ev), cum + int(ev), float(el), round(t_start + float(el) - t_c, 3), T, cur, best,
                                 '%.9f' % (-bm / W[prob]), event, state])
            cum += int([r for r in rows if r[5] == 'end'][-1][0])
        for o in official:
            if o['problem'] != prob:
                continue
            out_rows.append([prob, 'official_evaluator', '', '', '', round(o['time'] - t_c, 3), '', '', '', '%.9f' % o['fitness'],
                             'official_eval:' + o.get('note', ''), ' '.join('%.17g' % v for v in o['x'])])
        for t_start, run_id, rows in runs:
            end = [r for r in rows if r[5] == 'end'][-1]
            run_summary.append([prob, run_id, round(t_start - t_c, 3), float(end[1]), int(end[0]), int(end[4]),
                                '%.9f' % (-int(end[4]) / W[prob]), 'trace in evaluations log'])
        out_rows.sort(key=lambda r: r[5])
        with open(f'{BASE}/logs/{prob}_evaluations_log.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['problem', 'run_id', 'eval_in_run', 'cumulative_eval', 'elapsed_s_in_run', 'elapsed_s_since_campaign_start',
                        'temperature', 'current_min_count', 'best_min_count_in_run', 'score', 'event', 'chromosome'])
            w.writerows(out_rows)
        summary[prob] = dict(runs=len(runs), total_evaluations=cum, rows=len(out_rows),
                             new_best_rows=sum(1 for r in out_rows if r[10] == 'new_best'),
                             official_evals=sum(1 for r in out_rows if r[1] == 'official_evaluator'))
    # tuning batch whose per-run traces were overwritten (identical file names in concurrent jobs)
    for row in csv.reader(open(f'{BASE}/work/batch_results.csv')):
        if row and row[0] in LOST_TRACE_TAGS:
            prob = row[1]
            run_summary.append([prob, f'{row[0]}_T0={row[4]}_T1={row[5]}_lam={row[6]}_s{row[2]}', '', float(row[3]), '', int(row[8]),
                                '%.9f' % (-int(row[8]) / W[prob]), 'trace lost (file-name collision); best value from engine stderr'])
    run_summary.sort(key=lambda r: (r[0], r[2] if r[2] != '' else -1))
    with open(f'{BASE}/logs/run_summary.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['problem', 'run_id', 'start_s_since_campaign_start', 'duration_s', 'evaluations', 'best_min_count', 'score', 'note'])
        w.writerows(run_summary)
    json.dump(summary, open(f'{BASE}/logs/log_summary.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
