#!/usr/bin/env python3
"""Audit personal validation batch receipts and publish only a path-free summary.

Pass every retained validation batch ZIP; never copy raw receipts or logs into Git.
The reference tables are not modified. Tool hash differences are reported because
a new checkout may legitimately differ from the one used for an earlier batch.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import math
import zipfile

from common import ROOT, sha256
from batch_summary import index
from fitness_claims import comparison_fields

KEY = ('challenge', 'problem_id', 'model')
FIELDS = (*KEY, 'platform', 'batch_sha256', 'public_best', 'ai_reported_fitness',
          'validated_fitness', 'current_fitness', 'feasible', 'matches_ai_reported',
          'matches_validated', 'status', 'result_sha256', 'note')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def key(row):
    return tuple(row[k] for k in KEY)


def number(value):
    return float(value) if value not in (None, '') else None


def audit(paths):
    references = index('summary.csv')
    claims = index('fitness-claims.csv')
    attempts, receipts = [], []
    seen = set()
    for path in paths:
        digest = sha256(path)
        if digest in seen:
            continue
        seen.add(digest)
        with zipfile.ZipFile(path) as z:
            require(z.testzip() is None, 'Corrupted report archive')
            b = json.loads(z.read('batch.json'))
            require(b['mode'] == 'verify', 'Expected a saved-solution validation batch')
            rows = list(csv.DictReader(io.StringIO(z.read('summary.csv').decode())))
            require(all(r['check'] == 'validation' for r in rows), 'Non-validation row')
            jobs = {key(j): j for j in b['jobs']}
            require(len(rows) == len(jobs) == len(b['jobs']) == len({key(r) for r in rows}),
                    'Repeated or missing jobs')
            platform = ('Linux x86-64 (Docker)' if b.get('execution_context', {}).get('kind') == 'linux_x86_64_docker'
                        else 'macOS arm64' if b['platform'].startswith('macOS-') and b['machine'] == 'arm64'
                        else f'{b["platform"].split("-")[0]} {b["machine"]}')
            tool_hashes = b.get('repository_tool_sha256', {})
            # Only relative published Python filenames can be looked up.
            require(all(Path(n).name == n and n.endswith('.py') for n in tool_hashes), 'Invalid tool filename')
            different = sorted(n for n, h in tool_hashes.items()
                               if not (ROOT/'tools'/n).is_file() or sha256(ROOT/'tools'/n) != h)
            for row in rows:
                k = key(row)
                j = jobs[k]
                step = j['steps']['archived']
                ref, claim = references[k], claims[k]
                require(row['status'] == step['status'], f'{k}: status mismatch')
                require(number(row['public_best']) == number(ref['archived_public_best']) and
                        number(row['ai_reported_fitness']) == number(claim['reported_fitness']) and
                        number(row['validated_fitness']) == number(claim['independently_verified_fitness']),
                        f'{k}: reference mismatch')
                require(sha256(ROOT/claim['source']) == claim['source_sha256'], f'{k}: claim hash mismatch')
                result_hash, note = '', ''
                if step.get('dictionary'):
                    member = 'cases/' + '/'.join(k) + '/archived.json'
                    require(step['dictionary'] == member, f'{k}: unexpected dictionary location')
                    raw = z.read(member)
                    result_hash = hashlib.sha256(raw).hexdigest()
                    r = json.loads(raw)
                    require(key(r) == k and r['verification_scope'] == 'archived_solution', f'{k}: wrong identity/scope')
                    current = number(row['current_fitness'])
                    require(current is not None and math.isfinite(current) and current == r['recomputed_fitness'],
                            f'{k}: current fitness mismatch')
                    expected = comparison_fields(*k, current)
                    require(r['reported_fitness_source'] == expected['reported_fitness_source'], f'{k}: claim source mismatch')
                    for flag, field in [('matches_ai_reported','matches_reported_fitness'),
                                        ('matches_validated','matches_independently_verified_fitness')]:
                        require(row[flag] == str(r[field]) == str(expected[field]), f'{k}: {flag} mismatch')
                    require(row['feasible'] == str(r['feasible']), f'{k}: feasibility mismatch')
                    if row['status'] == 'passed':
                        require(r['feasible'] and expected['matches_reported_fitness'] and
                                expected['matches_independently_verified_fitness'], f'{k}: invalid pass')
                    if row['status'] == 'failed' and r['feasible'] and not expected['matches_independently_verified_fitness']:
                        note = 'Feasible; fitness differs from reference'
                else:
                    require(not any(row[f] for f in ('current_fitness','feasible','matches_ai_reported','matches_validated')),
                            f'{k}: no result dictionary')
                    require(row['status'] != 'passed', f'{k}: pass without evaluator result')
                    if row['status'] == 'setup_failed':
                        prefix = 'environments/' + step['environment'] + '/'
                        # Keep a terse observed diagnostic, not personal paths/logs.
                        tails = [n for n in z.namelist() if n.startswith(prefix) and n.endswith('.stderr.txt.tail')]
                        if any(b'libtbb.so.12: cannot open shared object file' in z.read(n) for n in tails):
                            note = 'Missing libtbb.so.12; evaluation did not start'
                        else:
                            note = 'Environment installation failed; evaluation did not start'
                    elif row['status'] == 'unsupported_platform':
                        note = 'Evaluator environment requires Linux x86-64'
                attempts.append({k: row[k] for k in FIELDS if k in row} |
                                {'platform': platform, 'batch_sha256': digest,
                                 'result_sha256': result_hash, 'note': note})
            receipts.append(dict(sha256=digest, platform=platform, completed_utc=b['last_export_utc'],
                                 counts=dict(collections.Counter(r['status'] for r in rows)),
                                 tool_hash_count=len(tool_hashes), tool_hash_differences=different))
    attempts.sort(key=lambda r: (key(r), r['platform'], r['batch_sha256']))
    bycase = collections.defaultdict(list)
    for r in attempts:
        bycase[key(r)].append(r)
    counts = collections.Counter()
    for k in references:
        rows = bycase[k]
        if any(r['status'] == 'passed' for r in rows):
            counts['matched'] += 1
        elif any(r['current_fitness'] for r in rows):
            counts['evaluated_without_match'] += 1
        elif any(r['status'] == 'setup_failed' for r in rows):
            counts['setup_failed'] += 1
        else:
            counts['not_evaluated'] += 1
    return attempts, dict(schema_version=1, total_cases=len(references),
                          counts=dict(counts), receipts=receipts,
                          evaluated_attempts=sum(bool(r['current_fitness']) for r in attempts),
                          all_evaluated_attempts_feasible=all(r['feasible']=='True' for r in attempts if r['current_fitness']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('reports', nargs='+', type=Path)
    p.add_argument('--out', type=Path, default=ROOT/'results')
    a = p.parse_args()
    attempts, evidence = audit(a.reports)
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out/'repeat-validation.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(attempts)
    (a.out/'repeat-validation-evidence.json').write_text(json.dumps(evidence, indent=2)+'\n')
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    main()
