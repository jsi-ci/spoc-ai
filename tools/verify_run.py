#!/usr/bin/env python3
"""Independently verify and compare a compact new run-report.zip."""
import argparse,csv,hashlib,io,json,math,sys,zipfile
from decimal import Decimal
from pathlib import Path
from common import MODELS,challenge_path,load_json,sha256
from delivery_scheduling import audit_vector,triples,EVAL_SHA,DATA_SHA

def inspect_sources(c,info):
    model=info['model']
    manifest=load_json(c/'provenance-manifest.json')
    prefix=model+'/algorithm/'
    expected={row['repository_path'][len(prefix):]:row['sha256']
        for row in manifest['files']
        if row['repository_path'].startswith(prefix)
        and (info['challenge'] in ('08-interferometric-mission','09-torso-decompositions','10-keplerian-tomato-traveling-salesperson','11-luna-tomato-advertising','12-luna-tomato-logistics') or Path(row['repository_path']).suffix in ({'.py','.cpp','.c','.hpp','.h','.sh'} if info['challenge']=='05-morphing-rovers' else {'.py','.cpp','.c','.hpp','.h'}))}
    listed=info.get('staged_algorithm_sources')
    if listed is None:return None,0
    reported={row['path']:row['sha256'] for row in listed}
    matches=len(reported)==len(listed) and reported==expected and all(
        sha256(c/model/'algorithm'/p)==h for p,h in expected.items())
    return matches,len(reported)

def compare_allocations(original,new):
    a={x[0]:x[1:] for x in triples(original)}
    b={x[0]:x[1:] for x in triples(new)}
    windows=[{'station':s,'historical_days':original[2*s-2:2*s],
        'new_days':new[2*s-2:2*s],
        'identical':original[2*s-2:2*s]==new[2*s-2:2*s]} for s in range(1,13)]
    return dict(identical_asteroid_triples=sum(a[i]==b[i] for i in a),
        changed_station_assignments=sum(a[i][0]!=b[i][0] and a[i][0]!=0 and b[i][0]!=0 for i in a),
        changed_opportunity_same_assigned_station=sum(a[i][0]==b[i][0]!=0 and a[i][1]!=b[i][1] for i in a),
        newly_assigned=sum(a[i][0]==0 and b[i][0]!=0 for i in a),
        newly_unassigned=sum(a[i][0]!=0 and b[i][0]==0 for i in a),
        identical_window_count=sum(w['identical'] for w in windows),station_windows=windows)

def _verify_report(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or 'run.json' not in names:
            raise ValueError('Missing run.json or duplicate archive members')
        info=json.loads(z.read('run.json'));m=info['model']
        if info['challenge']=='12-luna-tomato-logistics':
            return verify_logistics_report(z,path,info)
        if info['challenge']=='11-luna-tomato-advertising':
            return verify_advertising_report(z,path,info)
        if info['challenge']=='10-keplerian-tomato-traveling-salesperson':
            return verify_kttsp_report(z,path,info)
        if info['challenge']=='09-torso-decompositions':
            return verify_torso_report(z,path,info)
        if info['challenge']=='08-interferometric-mission':
            return verify_interferometric_report(z,path,info)
        if info['challenge']=='07-programmable-cubes':
            return verify_cubes_report(z,path,info)
        if info['challenge']=='06-wormhole-transportation-network':
            return verify_wormhole_report(z,path,info)
        if info['challenge']=='05-morphing-rovers':
            return verify_morphing_report(z,path,info)
        if info['challenge']=='04-quantum-communications-constellations':
            return verify_quantum_report(z,path,info)
        if info['challenge']=='03-mining':
            return verify_mining_report(z,path,info)
        if info['challenge']=='02-trappist-tour':
            return verify_trappist_report(z,path,info)
        c=challenge_path(info['challenge'],info.get('problem_id','main'))
        if m not in MODELS:raise ValueError('Unknown model')
        common=dict(model=m,challenge=info['challenge'],problem_id=info.get('problem_id','main'),
            reported_status=info.get('status'),reported_through=info.get('through'),reported_quick=info.get('quick'),
            reported_execution_kind=info.get('execution_kind') or ('exploratory_reconstruction' if 'post-experiment orchestration' in info.get('scope','') else 'earlier_report'))
        if 'solution.json' not in names:
            return dict(**common,reported_error=info.get('error'),verification='No solution present. Inspect diagnostics.txt if included.'),False
        b=z.read('solution.json');hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
        x=json.loads(b);r=audit_vector(c,x);orig=load_json(c/m/'metadata.json')['result'];claimed=info.get('result',{})
        objective_ok=r['official_fitness']==claimed.get('official_fitness') and Decimal(r['exact_min_material'])==Decimal(str(claimed.get('exact_min_material','NaN')))
        input_ok=info.get('input_sha256')=={'evaluator':EVAL_SHA,'candidate_database':DATA_SHA}
        sources_ok,source_count=inspect_sources(c,info)
        stage_ok=(json.loads(z.read('stage-summary.json'))==info.get('stages')) if 'stage-summary.json' in names else None
        conv=None
        if 'convergence.csv' in names:
            rows=list(csv.DictReader(io.StringIO(z.read('convergence.csv').decode())))
            when=[float(row['elapsed_seconds']) for row in rows];fitness=[float(row['official_fitness']) for row in rows]
            valid=all(math.isfinite(v) for v in when+fitness) and all(t>=0 for t in when) and all(a<=b for a,b in zip(when,when[1:])) and all(a>b for a,b in zip(fitness,fitness[1:])) and len(rows)==info.get('new_convergence_improvements')
            conv=dict(records=len(rows),consistent=valid,last_record=rows[-1] if rows else None,last_score_matches_solution=bool(rows) and fitness[-1]==r['official_fitness'])
        old=load_json(c/m/'solution.json')
        comp=dict(archived_official_fitness=orig['official_fitness'],archived_exact_min_material=orig['exact_min_material'],
            same_official_fitness=r['official_fitness']==orig['official_fitness'],
            same_physical_objective=Decimal(r['exact_min_material'])==Decimal(orig['exact_min_material']),
            official_fitness_difference=r['official_fitness']-orig['official_fitness'],
            physical_shortfall_percent=float(100*(Decimal(orig['exact_min_material'])-Decimal(r['exact_min_material']))/Decimal(orig['exact_min_material'])),
            same_station_order=r['station_order']==orig['station_order'],
            **compare_allocations(old,x))
        result=dict(**common,report_sha256=sha256(path),solution_hash_matches=hash_ok,reported_objective_matches=objective_ok,
            reported_result_matches=r==claimed,reported_official_input_hashes_match=input_ok,
            reported_algorithm_source_hashes_match=sources_ok,reported_algorithm_source_count=source_count,
            stage_summary_matches=stage_ok,convergence=conv,recomputed_result=r,comparison=comp,
            note='The solution was independently evaluated. Reported hashes and internal record consistency were checked; the report alone cannot establish execution provenance or validate every intermediate evaluation.')
        ok=hash_ok and objective_ok and r==claimed and r['feasible'] and input_ok and sources_ok is not False and stage_ok is not False and (conv is None or (conv['consistent'] and (m!='chatgpt' or conv['last_score_matches_solution'])))
        return result,ok

def verify_logistics_report(z,path,info):
    from logistics import IDS,audit_vector,summary,comparison,input_hashes,historical_hashes,CID
    from common import ROOT,problem_path
    pid=info['problem_id']
    if info['model']=='claude':return verify_logistics_claude_report(z,info)
    if info['model']!='chatgpt' or pid not in IDS:raise ValueError('Unknown model or problem')
    c=problem_path(CID,pid);mode=info['execution_kind'];conditional=mode.startswith('conditional_')
    expected_mode={'matching-i':('delivered_fresh_search','conditional_prediversification_recipe'),'matching-ii':('delivered_fresh_recipe',),'trajectory-matching':('delivered_cold_trajectory','conditional_warm_trajectory')}[pid]
    if mode not in expected_mode:raise ValueError('Unknown execution kind')
    base=dict(challenge=CID,problem_id=pid,model='chatgpt',reported_status=info['status'],reported_through=info['through'],reported_execution_kind=mode,reported_historical_search_inputs_used=info['historical_search_inputs_used'])
    if 'solution.json' not in z.namelist():
        return dict(**base,reported_error=info.get('error'),reported_stages=info.get('stages'),verification='No returned solution; inspect the diagnostic and recorded stage statuses.'),False
    b=z.read('solution.json');x=json.loads(b);r=summary(audit_vector(c,pid,x));claim=info.get('result',{})
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    result_ok=all(k in r and (math.isclose(v,r[k],abs_tol=1e-7,rel_tol=0) if type(v) is float else v==r[k]) for k,v in claim.items()) and {'official_fitness','feasible','arithmetic_agrees','decision_dimension','selected'}<=set(claim)
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    expected=['original_matching_search'] if pid.startswith('matching') else ['original_warm_trajectory'] if conditional else ['regenerate_pairing','original_cold_trajectory']
    stages=info.get('stages',[]);stage_ok=[s['stage'] for s in stages]==expected and all(s['returncode']==0 for s in stages) and info.get('historical_search_inputs_used')==conditional and info.get('original_solution_used_as_search_input') is False
    hist=None
    if conditional and pid=='matching-i':
        prefix=load_json(c/'chatgpt/evidence/prefix-manifest.json')
        hist=info.get('historical_prefix')==prefix and info.get('historical_input_sha256')=={'matching/matching-i.csv.gz':prefix['prefix_sha256']}
    elif conditional:
        all_inputs=historical_hashes(c);pref='chatgpt/evidence/historical/'
        expected_hist={rel.removeprefix(pref):h for rel,h in all_inputs.items() if rel.startswith(pref+'trajectory/warm/')}
        hist=info.get('historical_input_sha256')==expected_hist
    else:stage_ok=stage_ok and not info.get('historical_input_sha256')
    rows=list(csv.DictReader(io.StringIO(z.read('convergence.csv').decode())))
    vals=[(int(row['evaluation']),float(row['elapsed_seconds']),float(row['official_fitness'])) for row in rows]
    conv=bool(vals) and all(t>=0 and math.isfinite(s) for i,t,s in vals) and all(a[0]<b[0] and a[1]<=b[1] and a[2]>b[2] for a,b in zip(vals,vals[1:])) and math.isclose(vals[-1][2],r['official_fitness'],abs_tol=1e-8,rel_tol=0)
    return dict(**base,solution_hash_matches=hash_ok,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,reported_historical_input_hashes_match=hist,reported_convergence_consistent=conv,recomputed_result=r,comparison=comparison(c,pid,r,x),note='Official fitness independently evaluated, including all transfer validations on the trajectory problem. Report hashes and stage consistency do not by themselves establish execution provenance.'),bool(hash_ok and result_ok and sources and inputs and stage_ok and hist is not False and conv and r['feasible'] and r['arithmetic_agrees'])

def verify_logistics_claude_report(z,info):
    from logistics import CID,IDS,audit_vector,summary,comparison,input_hashes
    from common import problem_path,ROOT
    pid=info['problem_id'];c=problem_path(CID,pid)
    mode=info['execution_kind'];conditional=mode=='conditional_archive_recipe'
    if pid not in IDS or mode not in ('conditional_archive_recipe','delivered_fresh_program') or conditional and pid!='trajectory-matching':raise ValueError('Unknown execution kind')
    base=dict(challenge=CID,problem_id=pid,model='claude',reported_status=info['status'],reported_quick=info.get('quick'),reported_execution_kind=mode,reported_historical_search_inputs_used=info['historical_search_inputs_used'])
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No returned solution'),False
    b=z.read('solution.json');x=json.loads(b);r=summary(audit_vector(c,pid,x));claim=info.get('result',{})
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    result_ok=set(claim)==set(r) and all(math.isclose(v,r[k],abs_tol=1e-7,rel_tol=0) if type(v) is float else v==r[k] for k,v in claim.items())
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    stage_ok=[s['stage'] for s in info.get('stages',[])]==['original_delivered_program'] and all(s['returncode']==0 for s in info['stages']) and info['historical_search_inputs_used']==conditional and info['original_solution_used_as_search_input'] is False
    hist=not info.get('historical_input_sha256')
    if conditional:
        row=next(r for r in load_json(ROOT/'challenges'/CID/'original-archive-manifest-claude.json')['files'] if r['archive_member'].endswith('/transfer_archive.sols.gz'))
        hist=info.get('historical_input_sha256',{}).get('compressed_archive_sha256')==row['sha256']
    return dict(**base,solution_hash_matches=hash_ok,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,reported_historical_input_hashes_match=hist,recomputed_result=r,comparison=comparison(c,pid,r,x,'claude'),note='Independent official evaluation checks the new solution; the historical winning sequence is not reconstructed by this delivered driver.'),bool(hash_ok and result_ok and sources and inputs and stage_ok and hist and r['feasible'] and r['arithmetic_agrees'])

def verify_advertising_report(z,path,info):
    from advertising import audit_vector,summary,comparison,input_hashes,historical_hashes
    from common import problem_path
    if info['model']=='claude':return verify_advertising_claude_report(z,info)
    if info['model']!='chatgpt':raise ValueError('Unknown model')
    c=problem_path(info['challenge'],info['problem_id']);mode=info['execution_kind']
    base=dict(challenge=info['challenge'],problem_id=info['problem_id'],model=info['model'],reported_status=info['status'],reported_through=info['through'],reported_execution_kind=mode,reported_quick=info.get('quick'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=summary(audit_vector(c,x))
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    claim=info.get('result',{});numerics={'mse','derived_mse','squared_error','error_margin'}
    result_ok=set(r)==set(claim) and all(math.isclose(r[k],claim[k],abs_tol=1e-8 if k=='squared_error' else 1e-12,rel_tol=0) if k in numerics else r[k]==claim[k] for k in r)
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    if mode not in ('conditional','fresh_selected_chain','search_only'):raise ValueError('Unknown advertising execution kind')
    conditional=mode=='conditional'
    expected=['original_refine'] if conditional else ['prepare','dive','search','refine'] if mode=='fresh_selected_chain' else ['prepare','dive','search']
    stages=info.get('stages',[]);stage_ok=[s['stage'] for s in stages]==expected and all(s['returncode']==0 for s in stages) and info.get('historical_search_inputs_used')==conditional
    historical=None
    if not conditional:
        from common import ROOT
        stage_ok=stage_ok and info.get('orchestration_sha256')==sha256(ROOT/'tools/advertising_chain.py')
    if conditional:
        all_inputs=historical_hashes(c)
        expected_inputs={rel:all_inputs['chatgpt/evidence/historical/'+rel] for rel in ('models/lp28.npz','records/w28_13.txt','records/w28_14.txt','records/w28_16.txt')}
        historical=info.get('historical_input_sha256')==expected_inputs
    conv=list(csv.DictReader(io.StringIO(z.read('convergence.csv').decode())))
    coords=[(float(row['elapsed_seconds']),float(row['official_fitness']),float(row['mse'])) for row in conv]
    converges=bool(coords) and all(t>=0 and all(math.isfinite(v) for v in (t,s,e)) for t,s,e in coords) and all(a[0]<=b[0] and a[1:]>b[1:] for a,b in zip(coords,coords[1:])) and coords[-1][1]==r['official_fitness'] and math.isclose(coords[-1][2],r['mse'],abs_tol=1e-12,rel_tol=0)
    stage_ok=stage_ok and info.get('original_solution_used_as_search_input') is False
    return dict(**base,reported_convergence_consistent=converges,solution_hash_matches=hash_ok,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,reported_historical_input_hashes_match=historical,recomputed_result=r,comparison=comparison(c,r,x),note='Official fitness and reconstruction MSE independently evaluated. Reported hashes and internal stage consistency are checked; a receipt alone cannot establish intermediate evaluation or execution provenance.'),bool(hash_ok and result_ok and sources and inputs and stage_ok and historical is not False and converges and r['feasible'] and r['score_agrees'] and r['mse_agrees'])

def verify_advertising_claude_report(z,info):
    from advertising import audit_vector,summary,comparison,input_hashes
    from common import problem_path
    c=problem_path(info['challenge'],info['problem_id'])
    base=dict(challenge=info['challenge'],problem_id=info['problem_id'],model='claude',reported_status=info['status'],reported_through=info['through'],reported_execution_kind=info['execution_kind'],reported_quick=info.get('quick'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=summary(audit_vector(c,x));hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    claim=info.get('result',{});numerics={'mse','derived_mse','squared_error','error_margin'}
    result_ok=set(r)==set(claim) and all(math.isclose(r[k],claim[k],abs_tol=1e-8 if k=='squared_error' else 1e-12,rel_tol=0) if k in numerics else r[k]==claim[k] for k in r)
    result_ok=result_ok and r['official_fitness']==info.get('original_reported_score') and math.isclose(r['mse'],info.get('original_reported_mse',math.inf),abs_tol=1e-12,rel_tol=0)
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    budget=120 if info.get('quick') else 2700
    stages=info.get('stages',[]);cmd=stages[0].get('command',[]) if len(stages)==1 else []
    stage_ok=(info['execution_kind']=='delivered_entrypoint' and info.get('historical_search_inputs_used') is False and info.get('original_solution_used_as_search_input') is False
        and info.get('settings')==dict(time_seconds=budget,workers=2,seed=1,k_min=28,k_start=32)
        and len(stages)==1 and stages[0]['stage']=='original_luna_opt' and stages[0]['returncode']==0
        and len(cmd)==13 and cmd[:4]==['luna_opt.py','--official','official','--out'] and cmd[5:]==['--time',str(budget),'--workers','2','--seed','1','--k-min','28'])
    conv=list(csv.DictReader(io.StringIO(z.read('convergence.csv').decode())))
    coords=[(float(row['elapsed_seconds']),float(row['official_fitness'])) for row in conv]
    converges=bool(coords) and all(t>=0 and math.isfinite(t) and math.isfinite(s) for t,s in coords) and all(a[0]<=b[0] and a[1]>b[1] for a,b in zip(coords,coords[1:])) and coords[-1][1]==r['official_fitness']
    return dict(**base,reported_convergence_consistent=converges,solution_hash_matches=hash_ok,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,recomputed_result=r,comparison=comparison(c,r,x,'claude'),note='Official fitness and reconstruction MSE independently evaluated. Report consistency does not establish historical execution provenance.'),bool(hash_ok and result_ok and sources and inputs and stage_ok and converges and r['feasible'] and r['score_agrees'] and r['mse_agrees'] and r['fleet_count_matches'])

def kttsp_result_agrees(result, claim):
    """Compare receipt fields; allow roundoff in derived continuous sums only."""
    dv_keys={'total_delta_v_m_s','max_regular_delta_v_m_s','max_delta_v_m_s'}
    if set(result)!=set(claim):return False
    for k,v in result.items():
        w=claim[k]
        if v is not None and w is not None and k in dv_keys:
            if not math.isclose(v,w,abs_tol=1e-5,rel_tol=1e-10):return False
        elif v is not None and w is not None and k=='total_wait_days':
            if not math.isclose(v,w,abs_tol=1e-10,rel_tol=0):return False
        elif v!=w:return False
    return True

def verify_kttsp_report(z,path,info):
    from kttsp import audit_vector,summary,comparison,input_hashes
    from common import problem_path
    model=info['model']
    if model not in MODELS:raise ValueError('Unknown model')
    c=problem_path(info['challenge'],info['problem_id']);pid=info['problem_id']
    base=dict(challenge=info['challenge'],problem_id=pid,model=info['model'],reported_status=info['status'],reported_through=info['through'],reported_execution_kind=info.get('execution_kind'),reported_quick=info.get('quick'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=summary(audit_vector(c,x))
    hashes=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    claim=info.get('result',{})
    result_ok=kttsp_result_agrees(r,claim)
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    stages=info.get('stages',[]);stage_ok=[s['stage'] for s in stages]==['build','search'] and all(s['returncode']==0 for s in stages)
    if model=='claude':
        from kttsp_physical import audit
        phys=audit(c,x);phys.pop('transfers')
        reported=info.get('physical_verification',{})
        physical_ok=phys['physical_feasible'] and reported.get('physical_feasible') is True and reported.get('derived_fitness')==phys['derived_fitness'] and reported.get('exception_count')==phys['exception_count']
        stage_ok=len(stages)==1 and stages[0]['stage']=='original_pipeline' and stages[0]['command']==['sh','run_'+pid+'.sh'] and stages[0]['returncode']==0 and info.get('historical_search_inputs_used') is False
        curve=list(csv.DictReader(io.StringIO(z.read('convergence.csv').decode()))) if 'convergence.csv' in z.namelist() else []
        logs=info.get('logged_evaluations',{})
        curve_ok=bool(curve) and all(float(a['official_fitness'])>float(b['official_fitness']) and float(a['elapsed_seconds'])<=float(b['elapsed_seconds']) for a,b in zip(curve,curve[1:])) and abs(float(curve[-1]['official_fitness'])-r['official_fitness'])<=5.1e-10 and float(curve[-1]['official_fitness'])==logs.get('best')
        return dict(**base,solution_hash_matches=hashes,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,reported_convergence_consistent=curve_ok,recomputed_result=r,physical_verification=phys,reported_physical_verification_agrees=physical_ok,comparison=comparison(c,r,x,model),note='Official fitness and physical feasibility independently checked; historical reproduction is separate.'),bool(hashes and result_ok and sources and inputs and stage_ok and curve_ok and physical_ok and r['feasible'])
    return dict(**base,solution_hash_matches=hashes,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,recomputed_result=r,comparison=comparison(c,r,x),note='Both official instance copies and each transfer were independently evaluated. Reported hashes and stage consistency were checked; a receipt alone cannot establish intermediate evaluation or execution provenance.'),bool(hashes and result_ok and sources and inputs and stage_ok and r['feasible'])

def verify_torso_report(z,path,info):
    from torso import audit_set,comparison,input_hashes,cache_hashes
    from common import problem_path
    if info['model'] not in MODELS:raise ValueError('Unknown model')
    c=problem_path(info['challenge'],info['problem_id']);pid=info['problem_id']
    base=dict(challenge=info['challenge'],problem_id=pid,model=info['model'],reported_status=info['status'],reported_through=info['through'],reported_execution_kind=info.get('execution_kind'),reported_quick=info.get('quick'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=audit_set(c,x)
    hashes=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    result_ok=r==info.get('result')
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    if info['model']=='claude':
        from torso_claude_execute import settings
        stages=info.get('stages',[]);expected=[('search',settings(pid,info.get('quick',False))),('assemble',['src/official_check.py',pid])]
        stage_ok=[(s['stage'],s['command']) for s in stages]==expected and all(s['returncode']==0 for s in stages)
        return dict(**base,solution_hash_matches=hashes,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_stage_summary_consistent=stage_ok,recomputed_result=r,comparison=comparison(c,r,x,model='claude'),note='All members and negative hypervolume independently evaluated; the receipt cannot establish historical execution provenance.'),bool(hashes and result_ok and sources and inputs and stage_ok and info.get('historical_search_inputs_used') is False and r['feasible'] and r['aggregation_matches'])
    cache_ok=None;cached=info.get('historical_search_inputs_used')
    if pid=='medium':
        actual=info.get('cache_summary',{});expected=cache_hashes(c)
        entries=actual.get('files',{})
        cache_ok=set(entries)==set(expected) and all(entries[k]['archived_sha256']==h and entries[k]['generated_sha256'] for k,h in expected.items())
        if cache_ok:
            identical=all(entries[k]['generated_sha256']==h for k,h in expected.items())
            cache_ok=actual.get('all_bytes_match')==identical and (not cached or identical)
    stages=info.get('stages',[]);expected_stages=['medium_core','refine','relax','cutsearch','assemble'] if pid=='medium' and not cached else ['assemble']
    stage_ok=[s['stage'] for s in stages]==expected_stages and all(s['returncode']==0 for s in stages) and (not cached or pid=='medium')
    return dict(**base,solution_hash_matches=hashes,reported_result_matches=result_ok,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_cache_summary_consistent=cache_ok,reported_stage_summary_consistent=stage_ok,recomputed_result=r,comparison=comparison(c,r,x),note='All population members and official negative hypervolume were independently evaluated. Reported hashes and stage consistency were checked; the receipt alone cannot establish intermediate evaluation or execution provenance.'),bool(hashes and result_ok and sources and inputs and stage_ok and cache_ok is not False and r['feasible'] and r['aggregation_matches'])

def verify_interferometric_report(z,path,info):
    from interferometric import audit_vector,comparison,input_hashes,archived_matrix_hashes,CHAINS
    from common import problem_path
    if info['model'] not in MODELS:raise ValueError('Unknown model')
    c=problem_path(info['challenge'],info['problem_id']);pid=info['problem_id']
    base=dict(challenge=info['challenge'],problem_id=pid,model=info['model'],reported_status=info['status'],reported_through=info['through'],reported_execution_kind=info.get('execution_kind'),reported_quick=info.get('quick'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=audit_vector(c,x);claim=info.get('result',{})
    hashes=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    obj=math.isclose(r['official_fitness'],claim.get('official_fitness',math.inf),abs_tol=1e-14,rel_tol=0)
    grid=r['grid']==claim.get('grid')
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    stages=json.loads(z.read('stage-summary.json')) if 'stage-summary.json' in z.namelist() else None
    if info['model']=='claude':
        from interferometric_claude_execute import portable_finalize
        patch=hashlib.sha256(portable_finalize((c/'claude/algorithm/finalize.py').read_text()).encode()).hexdigest()==info.get('portable_finalize_sha256')
        ids=['sa-seed1'] if pid=='tiny' else ['pt-seed61','pt-seed71']
        stage_ok=stages==info.get('stages') and isinstance(stages,list) and [e['stage'] for e in stages]==ids and math.isclose(stages[-1]['retained_fitness'],r['official_fitness'],rel_tol=0,abs_tol=1e-14) and all(e['regenerated_initial_state']==(e['stage']=='pt-seed71') for e in stages)
        return dict(**base,solution_hash_matches=hashes,reported_objective_matches=obj,reported_grid_matches=grid,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_portability_patch_matches=patch,reported_stage_summary_consistent=stage_ok,recomputed_result=r,comparison=comparison(c,r,x,model='claude'),note='Official final solution, grid and bounds independently evaluated. Reported command and source provenance alone cannot establish historical execution.'),bool(hashes and obj and grid and sources and inputs and patch and stage_ok and info.get('historical_search_inputs_used') is False and r['feasible'] and r['aggregation_matches'])
    ids=CHAINS[pid] if pid!='tiny' else ['tiny']
    stage_ok=stages==info.get('stages') and isinstance(stages,list) and [e['stage'] for e in stages]==ids and sum(e['logged_evaluations'] for e in stages)==info.get('logged_search_evaluations') and any(math.isclose(e['best_fitness'],r['official_fitness'],abs_tol=1e-14,rel_tol=0) and e['best_grid']==r['grid'] for e in stages)
    matrices=None
    if pid!='tiny':
        report=info.get('matrix_summary',{});matrices=all(key in report and report[key]['archived_array_hashes']==archived_matrix_hashes(c,key) and report[key]['all_used_arrays_match']==(report[key]['regenerated_array_hashes']==report[key]['archived_array_hashes']) for key in ('dro','halo'))
    return dict(**base,solution_hash_matches=hashes,reported_objective_matches=obj,reported_grid_matches=grid,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_matrix_summary_consistent=matrices,reported_stage_summary_consistent=stage_ok,recomputed_result=r,comparison=comparison(c,r,x),note='Official final solution, grid and bounds were independently evaluated. Reported hashes and stage-summary consistency were checked; the receipt alone cannot establish intermediate evaluation or execution provenance.'),bool(hashes and obj and grid and sources and inputs and stage_ok and matrices is not False and r['feasible'] and r['aggregation_matches'])

def verify_cubes_report(z,path,info):
    from programmable_cubes import audit_vector,comparison,input_hashes,compact
    from common import problem_path
    model=info['model']
    if model not in MODELS:raise ValueError('Unknown model')
    c=problem_path(info['challenge'],info['problem_id'])
    base=dict(challenge=info['challenge'],problem_id=info['problem_id'],model=info['model'],reported_status=info['status'],reported_through=info['through'],reported_execution_kind=info.get('execution_kind'),reported_quick=info.get('quick'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=audit_vector(c,x)
    hashes=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    obj=math.isclose(r['official_fitness'],info.get('result',{}).get('official_fitness',math.inf),abs_tol=1e-14,rel_tol=0)
    claimed=info.get('result',{})
    result_matches=obj and all(claimed.get(k)==r[k] for k in r if k not in ('official_fitness','derived_fitness')) and math.isclose(r['derived_fitness'],claimed.get('derived_fitness',math.inf),abs_tol=1e-14,rel_tol=0)
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes(c)
    same=compact(x)==compact(load_json(c/model/'solution.json'))
    seed_ok=None
    if info.get('historical_search_inputs_used') and model=='claude':
        seed_ok=False
    elif info.get('historical_search_inputs_used'):
        expected=next(row['sha256'] for row in load_json(c/'provenance-manifest.json')['files'] if row['repository_path']=='chatgpt/evidence/final-stage-seed.json')
        seed_ok=sha256(c/'chatgpt/evidence/final-stage-seed.json')==info.get('historical_seed_sha256')==expected
    return dict(**base,solution_hash_matches=hashes,reported_objective_matches=obj,reported_result_matches=result_matches,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_historical_seed_hash_matches=seed_ok,recomputed_result=r,comparison=comparison(c,r,model),same_command_sequence=same,note='The official score and every issued command were independently checked. A run receipt alone cannot establish the provenance of the execution.'),bool(hashes and result_matches and sources and inputs and seed_ok is not False and r['feasible'] and r['aggregation_matches'])

def verify_wormhole_report(z,path,info):
    from wormhole import audit_vector,input_hashes
    from wormhole_execute import comparison,pool_hash
    from common import problem_path
    c=problem_path(info['challenge'],info['problem_id']);model=info['model']
    base=dict(challenge=info['challenge'],problem_id=info['problem_id'],model=model,reported_status=info['status'],reported_quick=info.get('quick'),reported_through=info['through'])
    if model not in MODELS:raise ValueError('Unknown model')
    if 'solution.json' not in z.namelist():return dict(**base,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');x=json.loads(b);r=audit_vector(c,x)
    hashes=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    obj=r['official_fitness']==info.get('result',{}).get('official_fitness')
    sources,n=inspect_sources(c,info);inputs=info.get('input_sha256')==input_hashes()
    conditional=info['through']=='conditional'
    if conditional:
        provenance_ok=(model=='claude' and info.get('historical_search_inputs_used') is True and info.get('historical_cut_pool_sha256')==pool_hash(c))
    else:
        provenance_ok=(info.get('historical_search_inputs_used') is False and not info.get('historical_cut_pool_sha256'))
    return dict(**base,solution_hash_matches=hashes,reported_objective_matches=obj,reported_algorithm_source_hashes_match=sources,reported_algorithm_source_count=n,reported_official_input_hashes_match=inputs,reported_search_input_provenance_matches=provenance_ok,recomputed_result=r,comparison=comparison(c,r,model),same_decision_vector=x==load_json(c/model/'solution.json'),note='The score and feasibility are independently evaluated; a receipt alone cannot establish the provenance of the execution.'),bool(hashes and obj and sources and inputs and provenance_ok and r['feasible'])

def verify_trappist_report(z,path,info):
    from trappist_tour import audit_set,historical_comparison,EVAL_SHA
    from common import problem_path
    m=info['model'];c=problem_path(info['challenge'],info.get('problem_id','main'))
    if m not in MODELS:raise ValueError('Unknown model')
    result=dict(model=m,challenge=info['challenge'],problem_id=info.get('problem_id','main'),reported_status=info.get('status'),reported_quick=info.get('quick'),reported_through=info.get('through'))
    if 'solution.json' not in z.namelist():return dict(**result,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');r=audit_set(c,json.loads(b));claimed=info.get('result',{})
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    objective_ok=math.isclose(r['official_fitness'],claimed.get('official_fitness',math.inf),rel_tol=0,abs_tol=.001) and r['solution_count']==claimed.get('solution_count')
    sources_ok,n=inspect_sources(c,info);input_ok=info.get('input_sha256')=={'evaluator':EVAL_SHA}
    result.update(solution_hash_matches=hash_ok,reported_objective_matches=objective_ok,reported_algorithm_source_hashes_match=sources_ok,reported_algorithm_source_count=n,reported_official_input_hashes_match=input_ok,recomputed_result={k:v for k,v in r.items() if k!='members'},comparison=historical_comparison(r,load_json(c/m/'metadata.json')),note='Independent score and feasibility check; a report alone cannot establish historical execution provenance.')
    return result,hash_ok and objective_ok and r['feasible'] and r['aggregation_matches'] and input_ok and sources_ok is True

def verify_mining_report(z,path,info):
    from mine_the_belt import audit_vector,summary,comparison,EVAL_SHA,DATA_SHA
    from common import problem_path
    m=info['model'];c=problem_path(info['challenge'],info.get('problem_id','main'))
    if m not in MODELS:raise ValueError('Unknown model')
    result=dict(model=m,challenge=info['challenge'],problem_id=info.get('problem_id','main'),reported_status=info.get('status'),reported_quick=info.get('quick'),reported_through=info.get('through'))
    if 'solution.json' not in z.namelist():return dict(**result,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');v=json.loads(b);r=audit_vector(c,v);claimed=info.get('result',{})
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    objective_ok=math.isclose(r['official_fitness'],claimed.get('official_fitness',math.inf),rel_tol=0,abs_tol=1e-7)
    sources_ok,n=inspect_sources(c,info);input_ok=info.get('input_sha256')=={'evaluator':EVAL_SHA,'candidate_database':DATA_SHA}
    result.update(solution_hash_matches=hash_ok,reported_objective_matches=objective_ok,reported_algorithm_source_hashes_match=sources_ok,reported_algorithm_source_count=n,reported_official_input_hashes_match=input_ok,recomputed_result=summary(r),comparison=comparison(r,load_json(c/m/'metadata.json'),v,load_json(c/m/'solution.json')),note='Independent score and full route check; a report alone cannot establish historical execution provenance.')
    return result,hash_ok and objective_ok and r['feasible'] and input_ok and sources_ok is True

def verify_quantum_report(z,path,info):
    from quantum_constellations import audit_set,comparison,EVAL_SHA,DATA_SHA
    from common import problem_path
    m=info['model'];c=problem_path(info['challenge'],info.get('problem_id','main'))
    if m not in MODELS:raise ValueError('Unknown model')
    result=dict(model=m,challenge=info['challenge'],problem_id=info.get('problem_id','main'),reported_status=info.get('status'),reported_quick=info.get('quick'),reported_through=info.get('through'),reported_execution_kind=info.get('execution_kind'),reported_historical_search_inputs_used=info.get('historical_search_inputs_used'))
    if 'solution.json' not in z.namelist():return dict(**result,reported_error=info.get('error'),verification='No solution present'),False
    b=z.read('solution.json');v=json.loads(b);r=audit_set(c,v,workers=4);claimed=info.get('result',{})
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    objective_ok=math.isclose(r['official_fitness'],claimed.get('official_fitness',math.inf),rel_tol=0,abs_tol=1e-5) and r['solution_count']==claimed.get('solution_count')
    sources_ok,n=inspect_sources(c,info);input_ok=info.get('input_sha256')=={'evaluator':EVAL_SHA,'rover_database':DATA_SHA}
    result.update(solution_hash_matches=hash_ok,reported_objective_matches=objective_ok,reported_algorithm_source_hashes_match=sources_ok,reported_algorithm_source_count=n,reported_official_input_hashes_match=input_ok,recomputed_result={k:v for k,v in r.items() if k!='members'},comparison=comparison(r,load_json(c/m/'metadata.json'),v,load_json(c/m/'solutions.json')),note='Independent score and feasibility check; the report alone cannot establish historical execution provenance.')
    return result,hash_ok and objective_ok and r['feasible'] and r['aggregation_matches'] and input_ok and sources_ok is True

def verify_morphing_report(z,path,info):
    from morphing_rovers import audit_vector,summary,comparison,input_hashes
    from common import problem_path
    m=info['model'];c=problem_path(info['challenge'],info.get('problem_id','main'))
    if m not in MODELS:raise ValueError('Unknown model')
    result=dict(model=m,challenge=info['challenge'],problem_id=info.get('problem_id','main'),reported_status=info.get('status'),reported_quick=info.get('quick'),reported_through=info.get('through'))
    if 'solution.json' not in z.namelist():return dict(**result,reported_error=info.get('error'),verification='No solution present (staging/preflight alone is not a solution reproduction).'),False
    b=z.read('solution.json');v=json.loads(b);r=audit_vector(c,v);claimed=info.get('result',{})
    hash_ok=hashlib.sha256(b).hexdigest()==info.get('solution_sha256')
    objective_ok=math.isclose(r['official_fitness'],claimed.get('official_fitness',math.inf),rel_tol=0,abs_tol=1e-6) and r['samples_reached']==claimed.get('samples_reached')
    sources_ok,n=inspect_sources(c,info);input_ok=info.get('input_sha256')==input_hashes(c)
    result.update(solution_hash_matches=hash_ok,reported_objective_matches=objective_ok,reported_algorithm_source_hashes_match=sources_ok,reported_algorithm_source_count=n,reported_official_input_hashes_match=input_ok,recomputed_result=summary(r),comparison=comparison(r,load_json(c/m/'metadata.json'),v,load_json(c/m/'solution.json')),note='Independent score and feasibility check; the report alone cannot establish historical execution provenance.')
    return result,hash_ok and objective_ok and r['feasible'] and r['aggregation_matches'] and input_ok and sources_ok is True

def verify_report(path):
    """Validate a new report; compare its result to historical evidence separately."""
    from fitness_claims import comparison_fields, agreement, matches, TOLERANCES
    result,ok=_verify_report(path)
    with zipfile.ZipFile(path) as z:
        info=json.loads(z.read('run.json'))
    recomputed=(result.get('recomputed_result') or {}).get('official_fitness')
    new_claim=(info.get('result') or {}).get('official_fitness')
    historical=comparison_fields(info['challenge'],info.get('problem_id','main'),info['model'],recomputed)
    status=agreement(recomputed,new_claim,tolerance='0.0000001' if info['challenge'].startswith('12-') else TOLERANCES[info['challenge'][:2]])
    result.update(
        new_run_reported_fitness=new_claim,
        recomputed_fitness=recomputed,
        matches_new_run_reported_fitness=matches(status),
        historical_reported_fitness=historical['reported_fitness'],
        historical_reported_fitness_text=historical['reported_fitness_text'],
        historical_reported_fitness_source=historical['reported_fitness_source'],
        independently_verified_historical_fitness=historical['independently_verified_fitness'],
        historical_reported_fitness_agreement=historical['reported_fitness_agreement'],
        matches_historical_reported_fitness=historical['matches_reported_fitness'],
        matches_independently_verified_historical_fitness=historical['matches_independently_verified_fitness'],
    )
    return result,ok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path,help='Path to a generated run-report.zip (use tools/list_runs.py to locate one)')
    a=p.parse_args()
    if not a.report.is_file():
        p.exit(2,f'Report not found: {a.report}\nRun the optimization first, then use python tools/list_runs.py to locate the generated ZIP.\n')
    try:
        result,ok=verify_report(a.report)
    except (OSError,ValueError,KeyError,ImportError,zipfile.BadZipFile) as e:
        p.exit(2,f'Could not verify report: {e}\n')
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if ok else 2
if __name__=='__main__':sys.exit(main())
