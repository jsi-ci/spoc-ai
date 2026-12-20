#!/usr/bin/env python3
"""Build the external Delivery Scheduling data tree from the original/local recovered archives.
Leaves source files untouched; validates every raw file and re-scores complete schedules.
"""
import argparse, csv, gzip, hashlib, io, json, shutil, tempfile, zipfile, sys
from collections import Counter
from pathlib import Path
from common import ROOT,CHALLENGE,challenge_path,load_json,sha256,write_json
from delivery_scheduling import audit_vector,reconstruct_chatgpt,reconstruct_claude

FIELDS=['model','record_id','elapsed_seconds','clock_origin','timestamp_semantics','stage','run_id','record_kind','official_fitness_reported','official_fitness_recomputed','exact_min_material','feasible','eq_asteroids','eq_opportunities','ineq_gap','ineq_arrivals','in_bounds','decision_vector_json']

def copy_and_check(f,target,expected):
    target.parent.mkdir(parents=True,exist_ok=True);h=hashlib.sha256()
    with target.open('wb') as g:
        for chunk in iter(lambda:f.read(1024*1024),b''):g.write(chunk);h.update(chunk)
    if h.hexdigest()!=expected:raise ValueError(f'SHA-256 mismatch: {target.name}')

def normalize(c,folder,model):
    source=folder/model/'raw'/('evaluations.csv' if model=='chatgpt' else 'solutions_log.csv'); normalized=folder/model/'normalized';normalized.mkdir(); dest=normalized/'complete_schedules.csv.gz'; rows=0; mismatches=0; distinct=set(); best=[]; incumbent=float('inf'); all_feasible=True
    with source.open(newline='') as f,gzip.open(dest,'wt',newline='') as g:
        writer=csv.DictWriter(g,fieldnames=FIELDS);writer.writeheader()
        for row in csv.DictReader(f):
            v=reconstruct_chatgpt(c,row) if model=='chatgpt' else reconstruct_claude(row); r=audit_vector(c,v); rows+=1; distinct.add(tuple(v)); all_feasible &= r['feasible']
            if model=='chatgpt':
                reported=row['score']; elapsed=row['elapsed_seconds']; kind='verification_replay' if row['stage']=='replay' else 'recorded_complete_evaluation'; run=row['worker']; timestamp='evaluation wall-clock time'; tol=0.0
                residuals=[float(row[k]) for k in ('eq_asteroids','eq_opportunities','ineq_gap','ineq_arrivals')]
                if r['constraint_residuals']!=residuals or bool(int(row['in_bounds']))!=r['in_bounds'] or bool(int(row['feasible']))!=r['feasible']:mismatches+=1
            else:
                reported=row['official_fitness'];elapsed=row['elapsed_s'];kind='retained_run_best';run=row['run'];timestamp='run end ('+row['elapsed_source']+')';tol=5.00001e-7
                residuals=[float(row[k]) for k in ('eq1','eq2','ineq_gap','ineq_arrival')]
                # Claude reports floating gap residuals to four decimal places.
                if any(abs(a-b)>5.00001e-5 for a,b in zip(r['constraint_residuals'],residuals)):mismatches+=1
            if abs(r['official_fitness']-float(reported))>tol:mismatches+=1
            writer.writerow(dict(model=model,record_id=row['evaluation'],elapsed_seconds=elapsed,clock_origin='first optimization run',timestamp_semantics=timestamp,stage=row['stage'],run_id=run,record_kind=kind,official_fitness_reported=reported,official_fitness_recomputed=repr(r['official_fitness']),exact_min_material=r['exact_min_material'],feasible=int(r['feasible']),eq_asteroids=r['constraint_residuals'][0],eq_opportunities=r['constraint_residuals'][1],ineq_gap=r['constraint_residuals'][2],ineq_arrivals=r['constraint_residuals'][3],in_bounds=int(r['in_bounds']),decision_vector_json=json.dumps(v,separators=(',',':'))))
            if kind!='verification_replay' and r['feasible'] and r['official_fitness']<incumbent:
                incumbent=r['official_fitness'];best.append(dict(model=model,record_id=row['evaluation'],elapsed_seconds=elapsed,timestamp_semantics=timestamp,stage=row['stage'],official_fitness=incumbent,exact_min_material=r['exact_min_material']))
    if mismatches or not all_feasible:raise ValueError(f'{model}: {mismatches} mismatches or infeasible schedule found')
    return dict(model=model,rows=rows,distinct_vectors=len(distinct),mismatches=mismatches,all_feasible=bool(all_feasible)),best

def audit_outer(folder):
    counts=Counter();first=None;previous=None;parts=[];n=0
    for i in range(1,7):
        path=folder/'claude/raw'/f'schedules_log_part{i}.csv.gz'; part=Counter(); start=None;end=None
        # All six logs are original gzip CSVs. Check continuity, record types, and exact count.
        with gzip.open(path,'rb') as f:
            h=f.readline().strip()
            if h!=b'evaluation,elapsed_s,run,order_code,cut_times_ms,score,score_type':raise ValueError(f'Unexpected header: {path.name}')
            for l in f:
                k=int(l.split(b',',1)[0]); typ=l.rsplit(b',',1)[1].strip().decode()
                if typ not in ('lp','ub'):raise ValueError('Unknown outer-search score type')
                if (previous is None and k!=1) or (previous is not None and k!=previous+1):raise ValueError(f'Outer search log gap at {k}')
                if start is None:start=k
                previous=k;part[typ]+=1;end=k
        counts.update(part);n+=sum(part.values());parts.append(dict(part=i,first_id=start,last_id=end,rows=sum(part.values()),score_types=dict(part)));print('Outer log part',i,parts[-1],flush=True)
    if n!=9352580:raise ValueError(f'Expected 9,352,580 rows, found {n}')
    return dict(rows=n,score_types=dict(counts),parts=parts,continuity_verified=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',nargs='?',choices=[CHALLENGE],default=CHALLENGE);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--source-dir',type=Path,required=True,help='Folder containing both original challenge ZIPs, part3/part4 and load-pools.zip');p.add_argument('--out',type=Path,help='New directory (default data/01-delivery-scheduling/main)');p.add_argument('--chatgpt-zip',type=Path);p.add_argument('--claude-zip',type=Path);p.add_argument('--part3',type=Path);p.add_argument('--part4',type=Path);p.add_argument('--pool-zip',type=Path);p.add_argument('--skip-outer-scan',action='store_true',help='Skip row-count/continuity scan only; raw hashes are always checked');a=p.parse_args()
    c=challenge_path(a.challenge,a.problem);manifest=load_json(c/'data-manifest.json');out=(a.out or ROOT/'data'/a.challenge/a.problem).expanduser().resolve();out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError(f'Will not overwrite {out}')
    inputs={'chatgpt 01 Delivery Scheduling.zip':a.chatgpt_zip,'claude 01 Delivery Scheduling.zip':a.claude_zip,'schedules_log_part3.csv.gz':a.part3,'schedules_log_part4.csv.gz':a.part4,'load-pools.zip':a.pool_zip}; source={k:(v or a.source_dir/k).expanduser().resolve() for k,v in inputs.items()}
    for path in source.values():
        if not path.is_file():raise FileNotFoundError(path)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.delivery-data-') as tmp:
        d=Path(tmp)/'dataset';d.mkdir()
        for rec in manifest['files']:
            if 'source_archive' in rec:
                with zipfile.ZipFile(source[rec['source_archive']]) as z,z.open(rec['source_member']) as f:copy_and_check(f,d/rec['path'],rec['sha256'])
            else:
                with source[rec['source_file']].open('rb') as f:copy_and_check(f,d/rec['path'],rec['sha256'])
        g,bg=normalize(c,d,'chatgpt');cl,bc=normalize(c,d,'claude')
        convergence=d/'convergence.csv'; columns=list(bg[0]);
        with convergence.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=columns);w.writeheader();w.writerows(bg+bc)
        verification={'complete_schedule_logs':[g,cl],'outer_search':{'row_scan_skipped':True} if a.skip_outer_scan else audit_outer(d)}
        write_json(d/'assembly-verification.json',verification);shutil.copy2(c/'data-manifest.json',d/'source-manifest.json');d.rename(out)
    print(json.dumps(verification,indent=2));print('External data ready at',out)
if __name__=='__main__':main()
