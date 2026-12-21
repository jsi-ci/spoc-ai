"""Audit original Claude advertising log integrity and independently rescore a stratified sample.
Use --full-final for optional official replay of every final-run record.
"""
import argparse,csv,json,math,collections,random,numpy as np
from pathlib import Path
from advertising import CID,official,vector,active
from common import ROOT,problem_path,write_json,sha256,check_sha
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--full-final',action='store_true');args=parser.parse_args()
a=ROOT/'data'/CID/'original-claude';c=problem_path(CID,'main');m=c/'claude'
from common import load_json
manifest=load_json(ROOT/'challenges'/CID/'original-archive-manifest-claude.json')
for filename in ('evaluations.csv','final_run_evaluations.csv'):
    row=next(r for r in manifest['files'] if r['archive_member'].endswith('/'+filename));check_sha(a/filename,row['sha256'])
def read(p):return list(csv.DictReader(p.open()))
rows=read(a/'evaluations.csv');final=read(a/'final_run_evaluations.csv')
def pairs(row):return [(int(o),float(p)) for o,p in (s.split(':') for s in row['solution_orbit:phase'].split())]
def fleet(row):return tuple(sorted(pairs(row)))
def signature(row,final=False):
 return (row['spacecraft'],row['mismatched_samples' if final else 'internal_mismatches'],row['official_mse'],row['official_score'],row['feasible'],row['solution_orbit:phase'],('worker'+row['worker']+'_'+row['phase_of_search']) if final else row['run'])
assert [int(r['evaluation']) for r in rows]==list(range(1,len(rows)+1))
assert [int(r['evaluation']) for r in final]==list(range(1,len(final)+1))
assert all(float(x['elapsed_s'])<=float(y['elapsed_s']) for x,y in zip(rows,rows[1:]))
counter=collections.Counter();feas=collections.Counter();stages=collections.Counter();mismatch=collections.Counter();unique=set();bad_arithmetic=[];mins={};first={};run_groups=collections.defaultdict(list)
for r in rows:
 k=int(r['spacecraft']);e=float(r['official_mse']);score=float(r['official_score']);v=fleet(r)
 assert len(v)==k and all(0<=j<779 and 0<=ph<=math.tau for j,ph in v) and max(collections.Counter(j for j,_ in v).values())<=5
 unique.add(v);counter[k]+=1;stages[r['stage']]+=1;run_groups[(r['stage'],r['run'])].append(r)
 if abs(e*2710-int(r['internal_mismatches']))>1e-4:mismatch[r['stage']]+=1
 if bool(int(r['feasible'])):feas[k]+=1;first.setdefault(k,r)
 expected=k if e<=.05 else 3895+1000*(math.sqrt(e)-math.sqrt(.05))
 # MSE recorded to 8 decimals, score to 6, so penalty has finite rounding interval.
 if abs(expected-score)>2e-5 or bool(int(r['feasible']))!=(e<=.05):bad_arithmetic.append(int(r['evaluation']))
 if k not in mins or e<float(mins[k]['official_mse']):mins[k]=r
merged=[r for r in rows if r['stage']=='final run (delivered luna_opt.py)']
assert collections.Counter(signature(r) for r in merged)==collections.Counter(signature(r,True) for r in final)
by_sig=collections.defaultdict(list)
for r in merged:by_sig[signature(r)].append(float(r['elapsed_s']))
offsets=[by_sig[signature(r,True)].pop(0)-float(r['elapsed_s']) for r in final]
# Official replay sample: extrema, first feasible by fleet, every run's first/last row, both winners.
ids={int(r['evaluation']) for r in list(mins.values())+list(first.values())+[r for v in run_groups.values() for r in (v[0],v[-1])]+[r for r in rows if r['spacecraft']=='28' and r['feasible']=='1']}
rng=random.Random(11);ids.update(rng.sample(range(1,len(rows)+1),32))
udp=official(c);replays=[]
for i in sorted(ids):
 r=rows[i-1];x=vector(pairs(r));(s,),k,e=udp.fitness(np.asarray(x),postprocess=True)
 replays.append(dict(evaluation=i,stage=r['stage'],spacecraft=int(k),logged_score=float(r['official_score']),recomputed_score=float(s),logged_mse=float(r['official_mse']),recomputed_mse=float(e),same_feasible=bool(e<=.05)==bool(int(r['feasible']))))
mse_max=max(abs(r['logged_mse']-r['recomputed_mse']) for r in replays);score_max=max(abs(r['logged_score']-r['recomputed_score']) for r in replays)
out=dict(source_log_sha256=sha256(a/'evaluations.csv'),source_final_log_sha256=sha256(a/'final_run_evaluations.csv'),total_rows=len(rows),final_run_rows=len(final),distinct_unordered_fleets=len(unique),rows_by_stage=dict(stages),counts_by_fleet=dict(counter),feasible_by_fleet={k:feas[k] for k in counter},minimum_mse_by_fleet={k:float(v['official_mse']) for k,v in mins.items()},first_feasible_by_fleet={k:{'evaluation':int(r['evaluation']),'elapsed_seconds':float(r['elapsed_s']),'mse':float(r['official_mse'])} for k,r in first.items()},official_internal_disagreements_by_stage=dict(mismatch),arithmetic_disagreement_evaluations=bad_arithmetic,merged_final_rows_match=True,merged_final_clock_offset_min=min(offsets),merged_final_clock_offset_max=max(offsets),final_run_clock_reversals=sum(float(a['elapsed_s'])>float(b['elapsed_s']) for a,b in zip(final,final[1:])),first_28_evaluation=28702,delivered_28_evaluation=52029,final_run_winning_evaluation=2914,official_replay_sample_count=len(replays),sample_max_abs_mse_difference=mse_max,sample_max_abs_score_difference=score_max,sample_same_feasible=sum(r['same_feasible'] for r in replays),replay_scope='Stratified sample of original rounded phase records; not full ledger replay',sample_records=replays)
write_json(m/'log-audit.json',out)
print({k:v for k,v in out.items() if k!='sample_records'})

if args.full_final:
    import time
    t=time.monotonic();err=0.;score_err=0.;feasible=0;worst=[]
    for r in final:
        (score,),k,e=udp.fitness(np.asarray(vector(pairs(r))),postprocess=True)
        de=abs(float(e)-float(r['official_mse']));ds=abs(float(score)-float(r['official_score']))
        err=max(err,de);score_err=max(score_err,ds);feasible+=bool(e<=.05)==bool(int(r['feasible']))
        if de>5.1e-9 or ds>5.1e-7:worst.append(dict(evaluation=int(r['evaluation']),mse_difference=de,score_difference=ds))
    result=dict(rows=len(final),same_feasible=feasible,max_abs_mse_difference=err,max_abs_score_difference=score_err,rows_beyond_csv_rounding=worst,elapsed_wall_seconds=time.monotonic()-t,source_sha256=sha256(a/'final_run_evaluations.csv'),scope='Official replay of all final-run worker evaluations from rounded phase records')
    write_json(m/'final-ledger-replay-audit.json',result);print(result)
