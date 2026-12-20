#!/usr/bin/env python3
"""Repeat only the decisive optimization stage, using saved intermediate inputs, never the saved final vector."""
import argparse, importlib.util, importlib.metadata, json, os, platform, shutil, subprocess, sys, time, zipfile
from decimal import Decimal
from pathlib import Path
from common import ROOT,CHALLENGE,MODELS,challenge_path,load_json,write_json,check_sha,unique_run
from delivery_scheduling import audit_vector,parse_claude_solution,EVAL_SHA,DATA_SHA

def command(args,cwd,log=None):
    print('RUN', ' '.join(map(str,args)),flush=True)
    if log is None:subprocess.run(args,cwd=cwd,check=True)
    else:
        with log.open('w') as f:
            subprocess.run(args,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True)

def staged_problem(c,where,evaluator_name):
    src=c/'problem/evaluator.py'; data=c/'problem/data/spoc/scheduling/candidates.txt'; check_sha(src,EVAL_SHA);check_sha(data,DATA_SHA)
    dst=where/'data/spoc/scheduling/candidates.txt';dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(data,dst);shutil.copy2(src,where/evaluator_name)

def stage(c,model,out):
    for entry in load_json(c/'provenance-manifest.json')['files']:
        if entry['repository_path'].startswith(model+'/algorithm/'):
            check_sha(c/entry['repository_path'],entry['sha256'])
    work=out/'work';shutil.copytree(c/model/'algorithm',work)
    if model=='chatgpt':staged_problem(c,work,'esa.py')
    else:
        (work/'official').mkdir(exist_ok=True);staged_problem(c,work/'official','udp_official.py')
    return work

def extract_pools(c,archive,out):
    manifest=load_json(c/'data-manifest.json'); expected=manifest['pool_members']; dest=out/'pools';dest.mkdir()
    if not archive.is_file():raise FileNotFoundError(f'Missing recovered pool archive {archive}. Use --pool-archive or prepare_data.py.')
    # Extract only the explicit expected members to fixed names, and validate every byte stream.
    with zipfile.ZipFile(archive) as z:
        for name,expected_sha in expected.items():
            if z.namelist().count(name)!=1:raise ValueError(f'Missing/duplicate member {name}')
            with z.open(name) as f,(dest/name).open('wb') as g: shutil.copyfileobj(f,g)
            check_sha(dest/name,expected_sha)
    i=manifest['winning_pattern_index_zero_based']; line=(dest/'modesA.txt').read_text().splitlines()[i]
    if line.split()!=manifest['winning_pattern'].split():raise ValueError('Winning window pattern does not match manifest')
    return dest,i,[dest/n for n in manifest['pool_member_order']]

def prepare_claude(c,work,out,archive,compiler,no_native):
    pools,i,inputs=extract_pools(c,archive,out); opps=out/'opps.txt';src=work/'src';
    command([sys.executable,str(src/'prep_data.py'),str(work/'official/data/spoc/scheduling/candidates.txt'),str(opps)],work)
    mac=sys.platform=='darwin';lib=out/('libpricer.dylib' if mac else 'libpricer.so');flags=['-O3','-std=c++17','-fPIC','-dynamiclib' if mac else '-shared'];
    if not mac and not no_native:flags.append('-march=native')
    command([compiler,*flags,'-o',str(lib),str(src/'pricer.cpp')],work,out/'compile.log')
    return pools,i,inputs,opps,lib,flags

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('model',choices=MODELS);p.add_argument('--seconds',type=float,help='Per decisive solver stage (default 140 GPT, 300 Claude; wall time depends on hardware)');p.add_argument('--out',type=Path,help='New directory; existing directories are never overwritten');p.add_argument('--pool-archive',type=Path);p.add_argument('--compiler',default=os.environ.get('CXX','g++'));p.add_argument('--no-native',action='store_true',help='Omit -march=native on Linux');p.add_argument('--prepare-only',action='store_true',help='Stage code and integrity-check inputs; for Claude compile pricing kernel without running solver');a=p.parse_args();
    c=challenge_path(a.challenge,a.problem);seconds=a.seconds if a.seconds is not None else (140 if a.model=='chatgpt' else 300)
    if not 0<seconds<1e6:p.error('Invalid seconds')
    if not a.prepare_only and importlib.util.find_spec('highspy') is None:p.error('highspy missing: install the model requirements before running the optimization')
    if a.model=='claude' and not a.prepare_only and importlib.util.find_spec('scipy') is None:p.error('scipy missing: install Claude requirements')
    out=unique_run(a.challenge,a.model,a.out);work=stage(c,a.model,out); t=time.time(); info={'model':a.model,'challenge':a.challenge,'problem_id':a.problem,'scope':'decisive-stage reproduction using archived intermediate inputs','time_limit_seconds':seconds,'status':'prepared','original_final_vector_used_as_input':False,'output_directory':str(out)}
    os.environ.setdefault('MPLBACKEND','Agg')
    versions={}
    for name in ('numpy','matplotlib','highspy','scipy'):
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    info['environment']={'python':sys.version,'platform':platform.platform(),'packages':versions}
    write_json(out/'reproduction.json',info)
    if a.model=='chatgpt':
        if not (work/'champion_windows.txt').is_file():raise FileNotFoundError('Missing original selected windows')
        cmd=[sys.executable,str(work/'solve.py'),'optimize','--windows',str(work/'champion_windows.txt'),'--seconds',str(seconds),'--out',str(out/'solver')]; info['command']=cmd
        if not a.prepare_only:
            info['status']='running';write_json(out/'reproduction.json',info)
            try:command(cmd,work,out/'solver.log');vector=load_json(out/'solver/history.json')
            except (subprocess.CalledProcessError,FileNotFoundError) as e:
                info.update(status='solver_failed_or_no_schedule',error=str(e),elapsed_seconds=time.time()-t);write_json(out/'reproduction.json',info);print(f'Inspect {out}/solver.log',file=sys.stderr);return 2
    else:
        archive=(a.pool_archive or ROOT/'data'/a.challenge/a.problem/'claude/reproduction/load-pools.zip').expanduser().resolve()
        pools,i,inputs,opps,lib,flags=prepare_claude(c,work,out,archive,a.compiler,a.no_native);info['compile_flags']=flags
        # Original winning configuration is known; original exact per-pattern limit/command and code revision are not.
        cmd=[sys.executable,str(work/'src/pattern_bp.py'),'--opps',str(opps),'--lib',str(lib),'--patterns',str(pools/'modesA.txt'),'--only',str(i),'--z','9.5935','--per',str(seconds),'--tl',str(seconds+3600),'--t0',str(time.time()),'--res',str(out/'pattern.jsonl'),'--out',str(out/'schedule.sol'),'--savepool',str(out/'new_loads.cols'),*map(str,inputs)];info['command']=cmd
        if not a.prepare_only:
            info['status']='running';write_json(out/'reproduction.json',info)
            try:command(cmd,work,out/'solver.log')
            except subprocess.CalledProcessError as e:
                info.update(status='solver_failed',error=str(e),elapsed_seconds=time.time()-t);write_json(out/'reproduction.json',info);print(f'Inspect {out}/solver.log',file=sys.stderr);return 2
            sol=out/'schedule.sol'
            if not sol.is_file() or not sol.stat().st_size:
                info.update(status='no_schedule_returned',elapsed_seconds=time.time()-t);write_json(out/'reproduction.json',info);print('No solution returned; inspect pattern.jsonl and solver.log.');return 2
            vector=parse_claude_solution(c,max(sol.read_text().splitlines(),key=lambda l:float(l.split()[0])))
    if not a.prepare_only:
        write_json(out/'solution.json',vector);r=audit_vector(c,vector); original=load_json(c/a.model/'metadata.json')['result']; info.update(status='feasible_schedule' if r['feasible'] else 'infeasible_schedule',result=r,matches_original_official_score=r['official_fitness']==original['official_fitness'],matches_original_physical_objective=Decimal(r['exact_min_material'])==Decimal(original['exact_min_material']));
    info['elapsed_seconds']=time.time()-t;write_json(out/'reproduction.json',info);print(json.dumps(info,indent=2));return 0 if a.prepare_only or info['result']['feasible'] else 2
if __name__=='__main__':sys.exit(main())
