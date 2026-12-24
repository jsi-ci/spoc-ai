#!/usr/bin/env python3
"""Condense full-batch execution receipts into a small, auditable website dataset.

Raw reports, solution vectors, environments and full logs remain in local runs/.
The most recent batch covering each case is selected, not the best score.
This is a receipt audit, not an additional evaluation or algorithm execution.
"""
import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import zipfile
from common import ROOT

KEYS = ('challenge', 'problem_id', 'model')
KTTSP = '10-keplerian-tomato-traveling-salesperson'

def key(row):
    return tuple(row[k] for k in KEYS)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def close_wait(claim, computed):
    # The only tolerated receipt discrepancy is in this derived time sum,
    # at roundoff scale. Discrete and feasibility fields remain exact.
    return (set(claim) == set(computed)
            and all(claim[k] == computed[k] for k in claim if k != 'total_wait_days')
            and 'total_wait_days' in claim
            and abs(Decimal(str(claim['total_wait_days'])) -
                    Decimal(str(computed['total_wait_days']))) <= Decimal('1e-10'))

def audited_case(z, row, dataset, batch):
    k = key(row)
    prefix = 'cases/' + '/'.join(k) + '/'
    entry = dict(zip(KEYS, k))
    entry.update(batch=dataset, platform=batch['platform'], batch_started_utc=batch['created_utc'],
                 batch_status=row['status'], validated_fitness=row['validated_fitness'],
                 public_best=row['public_best'], reproduced_fitness=None, comparison=None,
                 public_comparison=None, status='not_executed', note='', elapsed_seconds=None)
    ns = set(z.namelist())
    if prefix+'run-report.zip' not in ns:
        entry['note'] = 'The batch did not produce an algorithm-execution receipt.'
        return entry
    raw = z.read(prefix+'run-report.zip')
    entry['run_report_sha256'] = digest(raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as q:
        info = json.loads(q.read('run.json'))
        assert key(info) == k, k
        assert info.get('quick') is False, k
        assert info.get('historical_search_inputs_used') is False, k
        assert info.get('original_solution_used_as_search_input') is False, k
        entry.update(execution_kind=info.get('execution_kind'),
                     elapsed_seconds=info.get('elapsed_wall_seconds'),
                     execution_status=info.get('status'),
                     historical_winning_run_reconstruction=info.get('historical_winning_run_reconstruction'))
        error = info.get('error', '')
        if 'hardware AVX-512' in error:
            entry['note'] = 'Not executed: the original C++ program requires hardware AVX-512 and GNU libmvec on Linux x86-64.'
            return entry
        if 'solution.json' not in q.namelist():
            entry['status'] = 'no_solution'
            if k[:2] == (KTTSP, 'large') and k[2] == 'claude':
                entry['note'] = 'The delivered pipeline completed without writing the expected feasible solution; the search log shows persistent infeasibility. The attempt also failed on macOS.'
            elif k == ('06-wormhole-transportation-network', 'main', 'chatgpt'):
                entry['note'] = 'The search reached its 18,000-node budget without finding a qualifying pair (confirmed by the local program log).'
            else:
                entry['note'] = 'The execution returned no solution.'
            return entry
        v = json.loads(z.read(prefix+'new_verification.json'))
        result = v['recomputed_result']
        assert key(v) == k, k
        assert v['solution_hash_matches'] is True, k
        assert digest(q.read('solution.json')) == info['solution_sha256'], k
        assert Decimal(row['current_fitness']) == Decimal(str(result['official_fitness'])), k
        assert v['matches_new_run_reported_fitness'] is True, k
        assert v.get('reported_algorithm_source_hashes_match', True) is True, k
        assert v.get('reported_official_input_hashes_match', True) is True, k
        # The batch verifier sometimes flags a derived wait-time sum differing
        # by a single ulp. Accept only this identified case, not arbitrary failures.
        if row['status'] != 'passed' and result['feasible']:
            assert k == (KTTSP, 'small', 'claude'), k
            assert v['reported_result_matches'] is False, k
            assert close_wait(info['result'],result), k
            assert v['reported_stage_summary_consistent'] and v['reported_convergence_consistent'], k
            assert v['reported_physical_verification_agrees'], k
            entry['note'] = 'The original verifier flagged a one-ulp difference in total waiting time; the fitness, decision vector and feasibility agree.'
        if not result['feasible']:
            assert info['status']=='completed_no_feasible_solution', k
            entry['status'] = 'infeasible'
            entry['penalty_fitness'] = row['current_fitness']
            if k == ('11-luna-tomato-advertising','main','chatgpt'):
                entry['note'] = f"The {result['spacecraft']}-spacecraft candidate had MSE {result['mse']:.10f}, exceeding the permitted {result['error_limit']:.2f}."
            else:
                entry['note'] = 'The returned solution failed feasibility validation.'
            return entry
        assert info['status']=='completed_full', k
        entry['status'] = 'feasible'
        entry['reproduced_fitness'] = row['current_fitness']
        entry['public_comparison'] = row['compared_with_public_best']
        current, reference = (Decimal(row[name]) for name in ('current_fitness','validated_fitness'))
        entry['comparison'] = ('exact' if current == reference else
            'within_numerical_precision' if k[0]==KTTSP and abs(current-reference)<=Decimal('1e-10') else
            'improved' if current<reference else 'worse')
        return entry

def audit(paths):
    all_cases = {}
    batches = []
    for path in paths:
        path=Path(path)
        with zipfile.ZipFile(path) as z:
            b=json.loads(z.read('batch.json'))
            assert b['status']=='finished' and b['mode']=='full', path
            rows=[r for r in csv.DictReader(io.StringIO(z.read('summary.csv').decode())) if r['check']=='reproduction']
            assert len(rows)==len(b['jobs']) and len(set(map(key,rows)))==len(rows), path
            dataset=path.name
            batches.append(dict(report=dataset, sha256=digest(path.read_bytes()), created_utc=b['created_utc'],
                                finished_utc=b['last_export_utc'],platform=b['platform'], cases=len(rows)))
            for row in rows:
                k=key(row)
                all_cases.setdefault(k,[]).append(audited_case(z,row,dataset,b))
    with (ROOT/'results/summary.csv').open(newline='',encoding='utf-8') as f:
        refs={key(r):r for r in csv.DictReader(f)}
    assert set(all_cases)==set(refs)
    results=[]
    for k, attempts in sorted(all_cases.items()):
        attempts.sort(key=lambda r:r['batch_started_utc'])
        # Latest attempted batch selected, including repeated failures.
        r=attempts[-1].copy()
        assert Decimal(r['validated_fitness'])==Decimal(refs[k]['official_fitness']), k
        assert Decimal(r['public_best'])==Decimal(refs[k]['archived_public_best']), k
        r['attempt_count']=len(attempts)
        results.append(r)
    return dict(schema_version=1, selection='Most recent batch for each model–problem combination; not best of multiple runs.',
                scope='Full delivered-algorithm execution from ESA data, excluding quick tests and conditional replays. The reports state no historical optimized input or saved solution was used. Full historical search reconstruction is not established by these receipts.',
                batches=sorted(batches,key=lambda r:r['created_utc']),results=results)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reports',nargs='+',type=Path)
    p.add_argument('--out',type=Path,default=ROOT/'results/reproduction-summary.json')
    a=p.parse_args()
    data=audit(a.reports)
    a.out.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    from collections import Counter
    print(Counter(r['status'] for r in data['results']))
    print(Counter(r['comparison'] for r in data['results'] if r['status']=='feasible'))
    print(Counter(r['public_comparison'] for r in data['results'] if r['status']=='feasible'))

if __name__=='__main__':main()
