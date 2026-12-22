"""Small human-readable companion to the full batch dictionaries.

No result is inferred from a missing report or from a successful build.
Reported and reference fitness come from the audited study tables; current
fitness and agreement flags come only from the actual batch dictionaries.
"""
import csv
from decimal import Decimal
from pathlib import Path
from common import ROOT,load_json

FIELDS=('challenge','problem_id','model','check','public_best','ai_reported_fitness',
        'validated_fitness','current_fitness','feasible','matches_ai_reported',
        'matches_validated','compared_with_public_best','status')

def index(name):
    with (ROOT/'results'/name).open(newline='',encoding='utf-8') as f:
        return {(r['challenge'],r['problem_id'],r['model']):r for r in csv.DictReader(f)}

def comparison(score,public,feasible):
    if score is None or public in ('',None):return ''
    if feasible is False:return 'infeasible'
    if feasible is not True:return ''
    a,b=Decimal(str(score)),Decimal(str(public))
    return 'improved' if a<b else 'matched' if a==b else 'worse'

def rows(state,path):
    scores=index('summary.csv');claims=index('fitness-claims.csv')
    for j in state['jobs']:
        key=tuple(j[k] for k in ('challenge','problem_id','model'))
        r=scores.get(key,{});claim=claims.get(key,{})
        common=dict(zip(('challenge','problem_id','model'),key))
        common.update(public_best=r.get('archived_public_best'),ai_reported_fitness=claim.get('reported_fitness'),validated_fitness=claim.get('independently_verified_fitness'))
        phases=[('archived','validation')]
        if state.get('mode') in ('full','quick'):phases.append(('new_verification','reproduction' if state['mode']=='full' else 'quick_test'))
        for phase,label in phases:
            step=j.get('steps',{}).get(phase,{})
            document=load_json(path/step['dictionary']) if step.get('dictionary') and (path/step['dictionary']).is_file() else {}
            if phase=='archived':
                feasible=document.get('feasible')
                reported=document.get('matches_reported_fitness')
                reference=document.get('matches_independently_verified_fitness')
            else:
                feasible=(document.get('recomputed_result') or {}).get('feasible')
                reported=document.get('matches_historical_reported_fitness')
                reference=document.get('matches_independently_verified_historical_fitness')
            value=document.get('recomputed_fitness')
            comp=comparison(value,common['public_best'],feasible)
            if reference is True and feasible is True:
                # Preserve the audited reference verdict (including known numerical effects).
                comp={'improved':'improved','matched':'matched','matched_optimum':'matched',
                      'numerical improvement due to summation order':'numerically_lower',
                      'below_public_best':'worse','not_improved':'worse','worse':'worse'}.get(r.get('comparison'),comp)
            status=step.get('status','not_run')
            if phase!='archived':
                run=j.get('steps',{}).get('execute',{})
                if status in ('skipped','not_run'):status=run.get('status',status)
                # Full execution status is distinct from whether its result validates.
                if run.get('optimizer_status') and run.get('optimizer_status')!='completed_full':
                    status=f"{run['optimizer_status']}; {status}"
            yield dict(common,check=label,current_fitness=value,feasible=feasible,matches_ai_reported=reported,matches_validated=reference,compared_with_public_best=comp,status=status)

def write_summary(state,path):
    path=Path(path);target=path/'summary.csv';tmp=target.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        writer.writeheader();writer.writerows(rows(state,path))
    tmp.replace(target)
    return target
