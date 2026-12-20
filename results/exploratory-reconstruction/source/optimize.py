#!/usr/bin/env python3
"""Complete execution from official problem data of the delivered algorithm mechanisms.
The orchestration is post-experiment code, not a reconstruction of every original trial.
No archived windows, pools or final solution are staged as search inputs.
"""
import argparse, csv, importlib.metadata, importlib.util, json, math, os, platform, shutil, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from common import ROOT,CHALLENGE,MODELS,challenge_path,load_json,write_json,check_sha,sha256,unique_run,execution_run_label
from delivery_scheduling import audit_vector,parse_claude_solution,EVAL_SHA,DATA_SHA
from reproduce import staged_problem

def run_command(args,cwd,log,timeout=None,stdin=None,stdout=None):
    args=list(map(str,args));print('RUN', ' '.join(args),flush=True)
    with log.open('w') as err:
        err.write('COMMAND '+json.dumps(args)+'\n');err.flush()
        if stdout is not None:
            with stdout.open('w') as dest:
                if stdin is not None:
                    with stdin.open() as inp: subprocess.run(args,cwd=cwd,stdin=inp,stdout=dest,stderr=err,check=True,timeout=timeout)
                else: subprocess.run(args,cwd=cwd,stdout=dest,stderr=err,check=True,timeout=timeout)
        else: subprocess.run(args,cwd=cwd,stdout=err,stderr=subprocess.STDOUT,check=True,timeout=timeout)

def parallel_commands(jobs,workers):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures=[ex.submit(run_command,*job) for job in jobs]
        for f in futures:f.result()

def clean_stage(c,model,out):
    """Use a source-only allowlist; never stage historical .txt pools, logs, or solutions."""
    work=out/'work';work.mkdir(); staged=[]
    for entry in load_json(c/'provenance-manifest.json')['files']:
        prefix=model+'/algorithm/';rel=entry['repository_path']
        if not rel.startswith(prefix) or Path(rel).suffix not in {'.py','.cpp','.hpp','.h'}:continue
        src=c/rel;check_sha(src,entry['sha256']);dest=work/rel[len(prefix):];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);staged.append({'path':dest.relative_to(work).as_posix(),'sha256':entry['sha256']})
    if model=='chatgpt':staged_problem(c,work,'esa.py')
    else:
        (work/'official').mkdir(exist_ok=True);staged_problem(c,work/'official','udp_official.py')
    return work,staged

def compiler_flags(a,work):
    # three.cpp includes GCC's umbrella header, which Apple Clang may not ship.
    # Supply a portable compatibility header without modifying archived source.
    compat=work/'compat'/'bits';compat.mkdir(parents=True)
    (compat/'stdc++.h').write_text('#pragma once\n'+''.join(f'#include <{x}>\n' for x in ('algorithm','array','cassert','chrono','cmath','cstdint','cstdio','cstdlib','cstring','fstream','functional','iomanip','iostream','limits','map','memory','numeric','random','set','sstream','string','tuple','unordered_map','unordered_set','utility','vector','ctime')))
    flags=['-O3','-std=c++17','-I',str(compat.parent)]
    if sys.platform!='darwin' and not a.no_native:flags.append('-march=native')
    return flags

def compile_model(a,work,out):
    flags=compiler_flags(a,work);shared=['-dynamiclib' if sys.platform=='darwin' else '-shared','-fPIC'];logs=out/'logs';logs.mkdir()
    if a.model=='chatgpt':
        run_command([a.compiler,*flags,'-ffast-math',*shared,'-o',work/'search.so',work/'search.cpp'],work,logs/'compile-search.log')
        run_command([a.compiler,*flags,'-o',work/'three',work/'dual/three.cpp'],work,logs/'compile-three.log')
    else:
        for x in ('outer_pt','int_chain','enum_modes','reduce_pool'):
            fast=['-ffast-math'] if x!='reduce_pool' else []
            args=[a.compiler,*flags,*fast,'-o',work/x,work/'src'/f'{x}.cpp']+(['-lz'] if x=='outer_pt' else [])
            run_command(args,work,logs/f'compile-{x}.log')
        lib=work/('libpricer.dylib' if sys.platform=='darwin' else 'libpricer.so')
        run_command([a.compiler,*flags,*shared,'-o',lib,work/'src/pricer.cpp'],work,logs/'compile-pricer.log')
    return flags

def prepare_claude_data(work,out):
    raw=out/'opps-all.txt';opps=out/'opps.txt';run_command([sys.executable,work/'src/prep_data.py',work/'official/data/spoc/scheduling/candidates.txt',raw],work,out/'logs/prep-data.log')
    rows=raw.read_text().splitlines();n,reported=map(int,rows[0].split());assert len(rows)-1==reported
    # The official evaluator's published variable bounds cap opportunity IDs at 7.
    kept=[line for line in rows[1:] if int(line.split()[2])<=7]
    opps.write_text(f'{n} {len(kept)}\n'+'\n'.join(kept)+'\n');return opps,{'raw_opportunities':reported,'search_opportunities':len(kept),'excluded_out_of_bounds':reported-len(kept)}

def run_chatgpt(a,work,out,t0,settings):
    # Child runs in source staging directory (official evaluator's relative paths).
    cfg=out/'settings.json';write_json(cfg,settings)
    run_command([sys.executable,Path(__file__).with_name('chatgpt_pipeline.py'),work,out,cfg,str(t0),a.through],work,out/'logs/chatgpt-pipeline.log')
    if a.through=='initial':return None,load_json(out/'stage-summary.json')
    return load_json(out/'candidate.json'),load_json(out/'stage-summary.json')

def fresh_claude_patterns(a,work,out,opps,settings,t0):
    logs=out/'logs'; workers=settings['workers']; begin=time.monotonic(); jobs=[]
    for k in range(workers):
        jobs.append(([work/'outer_pt',opps,settings['seed']+k,10+2*(k%2),0.005,0.07+0.02*(k%2),settings['outer_seconds'],t0,out/f'outer-{k}',out/f'outer-{k}.txt'],work,logs/f'outer-{k}.log'))
    parallel_commands(jobs,workers)
    lines=sorted([l.split() for k in range(workers) for l in (out/f'outer-{k}.txt').read_text().splitlines() if l.strip()],key=lambda q:-float(q[0]))
    if not lines:raise RuntimeError('No fresh outer-search proposals; increase --outer-seconds')
    top=float(lines[0][0]);refs=[];seen=set()
    for q in lines:
        order=tuple(q[1:13])
        if float(q[0])>=top-settings['margin'] and order not in seen and len(refs)<settings['max_reference_orders']:refs.append(q);seen.add(order)
    (out/'outer-references.txt').write_text(''.join(' '.join(q)+'\n' for q in refs)); timings={'outer_seconds':time.monotonic()-begin}; summary={'fresh_outer_references':len(refs),'best_outer_lp':top,'phase_wall_seconds':timings}
    if a.through=='initial':return None,summary
    t=time.monotonic();pat=[' '.join(q) for q in refs]; enum=[]
    for i in range(len(refs)):
        target=out/f'modes-{i}.txt'
        try:
            run_command([work/'enum_modes',opps,out/'outer-references.txt',i,.008,2000,top-settings['margin'],settings['max_patterns']*10,target],work,logs/f'enum-{i}.log',timeout=settings['enum_timeout']);enum.append({'reference':i,'status':'completed'})
            if target.is_file():pat.extend(target.read_text().splitlines())
        except subprocess.TimeoutExpired:
            enum.append({'reference':i,'status':'timeout; original fresh reference retained, no archived windows used'})
    # Deduplicate by actual order and cut tuple, keeping highest fresh LP estimate.
    ranked={}
    for line in pat:
        q=line.split()
        if len(q)==24 and (key:=tuple(q[1:])) not in ranked: ranked[key]=float(q[0])
        elif len(q)==24:ranked[key]=max(ranked[key],float(q[0]))
    ordered=sorted(ranked.items(),key=lambda x:-x[1])[:settings['max_patterns']];pattern=out/'patterns.txt';pattern.write_text(''.join(f'{v:.6f} '+ ' '.join(k)+'\n' for k,v in ordered));timings['enumeration_seconds']=time.monotonic()-t;summary.update(fresh_patterns=len(ordered),enumeration=enum)
    if not ordered:raise RuntimeError('No usable patterns from fresh outer search')
    return (pattern,top),summary

def scope_schedule_rows(c,files,stage):
    valid=[]; rejected=[]
    for f in files:
        if not f.exists():continue
        for i,line in enumerate(f.read_text().splitlines(),1):
            try:
                x=parse_claude_solution(c,line);r=audit_vector(c,x)
                if not r['feasible']:raise ValueError('infeasible official evaluation')
                valid.append({'vector':x,'result':r,'elapsed_seconds':float(line.split()[4]),'run_file':f.name,'record':i,'stage':stage})
            except (ValueError,KeyError,IndexError) as e:rejected.append({'run_file':f.name,'record':i,'error':str(e)})
    return valid,rejected

def seed_from_fresh_schedules(opps,records,output):
    """Ensure the master has available fresh columns even if harvesting is sparse."""
    ns={};lines=opps.read_text().splitlines()[1:]
    for idx,l in enumerate(lines):
        a,s,k,t,*_=map(int,l.split());ns[a,s,k]=(idx,t)
    count=0
    with output.open('w') as f:
        for rec in records:
            x=rec['vector'];station={s:[] for s in range(1,13)}
            for i in range(24,1044,3):
                a,s,k=map(int,x[i:i+3]);
                if s:station[s].append(ns[a,s,k])
            for s,lst in station.items():
                if not lst:continue
                f.write(f'{s} 0 {min(t for _,t in lst)} {max(t for _,t in lst)} '+ ' '.join(str(i) for i,t in sorted(lst))+'\n');count+=1
    return count

def best_physical(records):return max(records,key=lambda q:(Decimal(q['result']['exact_min_material']),-q['result']['official_fitness']))
def best_official(records):return min(records,key=lambda q:q['result']['official_fitness'])

def run_claude(a,c,work,out,t0,settings,opps):
    info,summary=fresh_claude_patterns(a,work,out,opps,settings,t0)
    if a.through=='initial':return None,summary
    pattern,top=info;timings=summary['phase_wall_seconds'];logs=out/'logs';workers=settings['workers'];n=summary['fresh_patterns'];t=time.monotonic()
    # This is the delivered pipeline's LP-relative target heuristic. The offset is a documented,
    # instance-tuned hyperparameter; no historical numerical optimum enters the run.
    z=top-settings['integrality_offset']; lower=max(.000001,z-settings['level_step']*(settings['levels']-1));floor=max(.000001,z)
    jobs=[]
    for k in range(min(workers,n)):
        jobs.append(([work/'int_chain',opps,pattern,settings['seed']+100+k,k,workers,n,settings['scan_seconds'],settings['replicas'],.0001,.003,.001,t0,out/f'scan-{k}',.01,0,5,0,lower,settings['pool_cap'],floor],work,logs/f'scan-{k}.log'))
    parallel_commands(jobs,workers);scan,rejected=scope_schedule_rows(c,sorted(out.glob('scan-*.sol')),'integer_tempering');timings['integer_scan_seconds']=time.monotonic()-t
    if not scan:raise RuntimeError('No feasible complete schedule from fresh integer search. Increase search budget.')
    records=list(scan);best=best_physical(records);summary.update(initial_lp_relative_target=z,integer_feasible_schedules=len(scan),invalid_candidate_records=rejected,initial_integer_best=best['result'])
    write_json(out/'integer-best.json',best['vector']);t=time.monotonic();seed_file=out/'fresh-schedule-loads.cols';seed_count=seed_from_fresh_schedules(opps,scan,seed_file)
    raw_pools=sorted(out.glob('scan-*.cols'));reduced=out/'fresh-reduced-pool.cols'
    # Preserve a broad pool including the actual fresh schedules; no historical loads used.
    run_command([work/'reduce_pool',opps,min(float(best['result']['exact_min_material']),lower),reduced,0,*raw_pools,seed_file],work,logs/'reduce-pool.log');timings['pool_reduction_seconds']=time.monotonic()-t;summary['fresh_seed_load_rows']=seed_count;summary['fresh_harvested_load_rows']=sum(sum(1 for _ in f.open()) for f in raw_pools);summary['fresh_reduced_load_rows']=sum(1 for _ in reduced.open());
    if a.through=='integer':
        with (out/'evaluations.jsonl').open('w') as f:
            for rec in sorted(records,key=lambda q:q['elapsed_seconds']):f.write(json.dumps(rec,separators=(',',':'))+'\n')
        return best_physical(records)['vector'],summary
    t=time.monotonic();lib=work/('libpricer.dylib' if sys.platform=='darwin' else 'libpricer.so');sweeps=[];prior=[reduced,seed_file];allcols=[]
    def sweep(target,tag):
        target=round(target,6); jobs=[];outs=[]; cols=[]
        for k in range(min(workers,n)):
            prefix=out/f'bp-{tag}-{k}'; sol=prefix.with_suffix('.sol');res=prefix.with_suffix('.jsonl');col=prefix.with_suffix('.cols');outs.append(sol);cols.append(col)
            cmd=[sys.executable,work/'src/pattern_bp.py','--opps',opps,'--lib',lib,'--patterns',pattern,'--z',f'{target:.6f}','--first',k,'--stride',workers,'--per',settings['bp_seconds'],'--tl',1e9,'--t0',t0,'--res',res,'--out',sol,'--savepool',col,*prior,*allcols];jobs.append((cmd,work,logs/f'bp-{tag}-{k}.log'))
        parallel_commands(jobs,workers);allcols.extend(f for f in cols if f.is_file());new,bad=scope_schedule_rows(c,outs,'branch_and_price');records.extend(new);summary['invalid_candidate_records'].extend(bad)
        status={}
        for p in out.glob(f'bp-{tag}-*.jsonl'):
            for l in p.read_text().splitlines():
                s=json.loads(l)['status'];status[s]=status.get(s,0)+1
        sweeps.append({'target':target,'pattern_statuses':status,'new_feasible_schedules':len(new),'best_exact_min_material':best_physical(records)['result']['exact_min_material']});return float(best_physical(records)['result']['exact_min_material'])
    current=float(best['result']['exact_min_material'])
    for level in range(settings['levels']):
        candidate=round(z-settings['level_step']*level,6)
        if candidate<=current:break
        new=sweep(candidate,f'down{level}')
        if new>current:current=new;break
    for level in range(settings['up_levels']):
        new=sweep(current+.000001,f'up{level}')
        if new<=current:break
        current=new
    timings['branch_and_price_seconds']=time.monotonic()-t;summary['branch_and_price_sweeps']=sweeps;summary['completed_schedule_records']=len(records)
    # Preserve all new retained feasible schedules, their timestamps and official evaluations.
    with (out/'evaluations.jsonl').open('w') as f:
        for r in sorted(records,key=lambda q:q['elapsed_seconds']):f.write(json.dumps(r,separators=(',',':'))+'\n')
    # Original pipeline ranks by physical min. Report that candidate AND the best official value.
    summary['best_physical_result']=best_physical(records)['result'];summary['best_official_result']=best_official(records)['result'];return best_physical(records)['vector'],summary

def settings_for(a):
    if a.model=='chatgpt':
        s=dict(seed=1100,initial_rounds=24,adaptive_rounds=30,three_rounds=320,three_steps=23000,screen_limit=1200,mip_candidates=10,mip_seconds=140)
        if a.quick:s.update(initial_rounds=2,adaptive_rounds=2,three_rounds=2,three_steps=2000,screen_limit=24,mip_candidates=2,mip_seconds=20)
    else:
        s=dict(seed=41,workers=2,outer_seconds=1500,scan_seconds=10,bp_seconds=250,max_patterns=400,max_reference_orders=8,enum_timeout=600,margin=.015,levels=4,up_levels=10,level_step=.0011,integrality_offset=.0382,replicas=10,pool_cap=40000)
        if a.quick:s.update(outer_seconds=10,scan_seconds=2,bp_seconds=15,max_patterns=4,max_reference_orders=1,enum_timeout=30,levels=2,up_levels=1,pool_cap=2000)
    for k in s:
        v=getattr(a,k,None)
        if v is not None:s[k]=v
        if k!='seed' and (not math.isfinite(s[k]) or s[k]<=0):raise ValueError(f'Positive setting required: {k}')
    if s['seed']<0 or s['seed']>2**30:raise ValueError('seed out of supported range')
    if a.model=='claude' and s['workers']>16:raise ValueError('Limit workers to 16 to avoid excessive memory use')
    return s

def write_convergence(run,model):
    rows=[]
    if model=='chatgpt' and (run/'evaluations.csv').exists():
        with (run/'evaluations.csv').open() as f:
            for r in csv.DictReader(f):
                if r['feasible']=='1':rows.append((float(r['elapsed_seconds']),float(r['score']),r['stage'],'evaluation completion'))
    elif model=='claude' and (run/'evaluations.jsonl').exists():
        for l in (run/'evaluations.jsonl').read_text().splitlines():
            r=json.loads(l);rows.append((r['elapsed_seconds'],r['result']['official_fitness'],r['stage'],'retained schedule run end'))
    if rows:
        best=float('inf');n=0
        with (run/'convergence.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['elapsed_seconds','official_fitness','stage','timestamp_semantics'])
            for elapsed,y,stage,clock in sorted(rows):
                if y<best:best=y;w.writerow([elapsed,y,stage,clock]);n+=1
        return n
    return 0

def receipt(run,report):
    report['new_convergence_improvements']=write_convergence(run,report['model'])
    if report['status']=='failed_or_interrupted':
        # Bounded diagnostic tails; full logs stay on the experimenter's machine.
        with (run/'diagnostics.txt').open('w') as f:
            for p in sorted((run/'logs').glob('*.log'))[-12:]:
                with p.open('rb') as g:g.seek(max(0,p.stat().st_size-8192));tail=g.read().decode(errors='replace')
                f.write(f'\n=== {p.name} ===\n{tail}')
    write_json(run/'run.json',report)
    with zipfile.ZipFile(run/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in ('run.json','solution.json','convergence.csv','stage-summary.json','diagnostics.txt'):
            p=run/name
            if p.is_file():z.write(p,name)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('model',choices=MODELS);p.add_argument('--quick',action='store_true',help='Reduced-budget complete pipeline smoke test, not historical performance benchmark');p.add_argument('--through',choices=['prepare','initial','integer','full'],default='full',help='Stop after requested stage. integer only supported for Claude.');p.add_argument('--out',type=Path);p.add_argument('--compiler',default=os.environ.get('CXX','g++'));p.add_argument('--no-native',action='store_true');p.add_argument('--seed',type=int)
    for opt in ('initial-rounds','adaptive-rounds','three-rounds','three-steps','screen-limit','mip-candidates','workers','max-patterns','max-reference-orders','levels','up-levels','replicas','pool-cap'):p.add_argument('--'+opt,type=int)
    for opt in ('mip-seconds','outer-seconds','scan-seconds','bp-seconds','enum-timeout','margin','level-step','integrality-offset'):p.add_argument('--'+opt,type=float)
    a=p.parse_args();s=settings_for(a)
    if a.model=='chatgpt' and a.through=='integer':p.error('--through integer is for Claude only')
    if a.through=='full' and importlib.util.find_spec('highspy') is None:p.error('highspy unavailable; install the model requirements before full execution. --through prepare/initial (Claude also integer) tests native stages independently.')
    if a.model=='claude' and a.through=='full' and importlib.util.find_spec('scipy') is None:p.error('scipy unavailable')
    c=challenge_path(a.challenge,a.problem);out=unique_run(a.challenge,execution_run_label(a.model,a.quick,a.through),a.out,problem=a.problem);t0=time.time();report={'schema_version':1,'challenge':a.challenge,'problem_id':a.problem,'model':a.model,'scope':'complete algorithm execution from official problem data (post-experiment orchestration)','status':'running','settings':s,'quick':a.quick,'through':a.through,'historical_search_inputs_used':False,'original_solution_used_as_search_input':False,'input_sha256':{'evaluator':EVAL_SHA,'candidate_database':DATA_SHA},'environment':{'python':sys.version,'platform':platform.platform(),'compiler':a.compiler,'packages':{}}}
    for name in ('numpy','matplotlib','highspy','scipy'):
        try:report['environment']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:report['environment']['packages'][name]=None
    try:
        work,source=clean_stage(c,a.model,out);report['staged_algorithm_sources']=source;report['compile_flags']=[f.replace(str(out),'<run>') for f in compile_model(a,work,out)];opps=None
        # All files designated as data come only from the shared official problem.
        if a.model=='claude':opps,report['search_data']=prepare_claude_data(work,out)
        report['preparation_seconds']=time.time()-t0
        if a.through=='prepare':report['status']='prepared';return 0
        if a.model=='chatgpt':vector,summary=run_chatgpt(a,work,out,t0,s)
        else:vector,summary=run_claude(a,c,work,out,t0,s,opps)
        report['stages']=summary;write_json(out/'stage-summary.json',summary)
        if vector is not None:
            r=audit_vector(c,vector);write_json(out/'solution.json',vector);report['result']=r;report['solution_sha256']=sha256(out/'solution.json')
            # Comparison is deliberately done only AFTER construction and independent evaluation.
            historical=load_json(c/a.model/'metadata.json')['result'];report['comparison']={'archived_official_fitness':historical['official_fitness'],'archived_exact_min_material':historical['exact_min_material'],'same_official_fitness':r['official_fitness']==historical['official_fitness'],'same_physical_objective':Decimal(r['exact_min_material'])==Decimal(historical['exact_min_material']),'official_fitness_difference':r['official_fitness']-historical['official_fitness']}
        report['status']='completed_full' if a.through=='full' and vector is not None and report['result']['feasible'] else 'completed_partial_stage' if a.through!='full' else 'no_feasible_schedule';return 0 if report['status']!='no_feasible_schedule' else 2
    except (Exception,KeyboardInterrupt) as e:
        report.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(f'Run failed: {e}; see {out}/logs',file=sys.stderr);return 2
    finally:
        report['elapsed_wall_seconds']=time.time()-t0;receipt(out,report);print('Run report:',out/'run-report.zip',flush=True)
if __name__=='__main__':sys.exit(main())
