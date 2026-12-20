"""Stage original Wormhole programs without changing their search routines."""
import argparse,shutil,subprocess,sys,time,platform,zipfile,os
from pathlib import Path
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from wormhole import CID,DB,data_root,input_hashes,audit_vector

POOL='subtour_cut_pool_from_development.pkl'

def pool_hash(c):
    rel='claude/evidence/'+POOL
    expected=next(row['sha256'] for row in load_json(c/'provenance-manifest.json')['files'] if row['repository_path']==rel)
    check_sha(c/rel,expected)
    return expected

def stage(c,out,model='chatgpt',with_cuts=False):
    work=out/'source';work.mkdir()
    manifest=load_json(c/'provenance-manifest.json');sources=[]
    prefix=model+'/algorithm/'
    for row in manifest['files']:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        p=c/rel;check_sha(p,row['sha256']);q=work/rel[len(prefix):];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
        if q.suffix in {'.py','.cpp','.c','.hpp','.h'}:sources.append(dict(path=rel[len(prefix):],sha256=row['sha256']))
    check_sha(c/'official/official.py',input_hashes()['evaluator'])
    if model=='chatgpt':shutil.copy2(c/'official/official.py',work/'official.py')
    else:check_sha(work/'official/udp_wormhole.py',input_hashes()['evaluator'])
    check_sha(data_root()/DB,input_hashes()['database']);(work/DB).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(data_root()/DB,work/DB)
    if with_cuts:
        pool_hash(c);shutil.copy2(c/'claude/evidence'/POOL,work/POOL)
    return work,sources

def comparison(c,r,model='chatgpt'):
    old=load_json(c/model/'metadata.json')['result']['official_fitness']
    return dict(archived_official_fitness=old,same_official_fitness=r['official_fitness']==old,official_fitness_difference=r['official_fitness']-old)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt','claude']);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--prepare-only',action='store_true');p.add_argument('--with-development-cuts',action='store_true',help='Claude only: replay the original final configuration using 1,210 archived development-generated subtour cuts (not fresh).');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    if a.with_development_cuts and a.model!='claude':p.error('Development cuts are only available for Claude.')
    if a.model=='claude' and os.name=='nt':p.error('Claude uses multiprocessing fork; run inside Linux or Windows WSL 2.')
    c=problem_path(CID,'main');label=a.model+('-conditional' if a.with_development_cuts else '-full');out=unique_run(CID,label+('-prepare' if a.prepare_only else ''),a.out);start=time.monotonic()
    settings=(dict(entrypoint='optimize.py',seed=109,nodes=18000,price=0.06,cutoff=273.8) if a.model=='chatgpt' else dict(entrypoint='wormhole_solver.py',seed=1,time_seconds=3600,gap=1.0,workers=2,development_cuts=a.with_development_cuts))
    d=dict(schema_version=1,challenge=CID,problem_id='main',model=a.model,status='running',quick=False,through='prepare' if a.prepare_only else ('conditional' if a.with_development_cuts else 'full'),execution_kind='conditional_delivered_entrypoint' if a.with_development_cuts else 'delivered_entrypoint',historical_winning_run_reconstruction='not_established',historical_search_inputs_used=a.with_development_cuts,original_solution_used_as_search_input=False,input_sha256=input_hashes(),environment=dict(python=sys.version,platform=platform.platform()),settings=settings)
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out,a.model,a.with_development_cuts)
        if a.with_development_cuts:d['historical_cut_pool_sha256']=pool_hash(c)
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            if a.model=='chatgpt':
                cmd=[sys.executable,str(work/'optimize.py'),'--output',str(out/'solver')]
                solution=out/'solver/best.json'
            else:
                cmd=[sys.executable,str(work/'wormhole_solver.py'),'--out',str(out/'solver'),'--time','3600','--gap','1.0','--seed','1']
                if a.with_development_cuts:cmd+=['--cut-pool',str(work/POOL)]
                solution=out/'solver/best_solution.json'
            d['command']=cmd
            print('Executing original search; log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:subprocess.run(cmd,cwd=work,stdout=log,stderr=subprocess.STDOUT,check=True)
            x=load_json(solution)[0]['decisionVector'];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=audit_vector(c,x);d['comparison']=comparison(c,d['result'],a.model);d['status']=('completed_conditional' if a.with_development_cuts else 'completed_full') if d['result']['feasible'] else 'infeasible';rc=0 if d['result']['feasible'] else 1
            d['same_decision_vector']=x==load_json(c/a.model/'solution.json')
            shutil.copy2(out/'solver/evaluations.csv',out/'evaluations.csv')
            if a.model=='claude':
                shutil.copy2(out/'solver/summary.json',out/'solver-summary.json')
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','evaluations.csv','solver-summary.json'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
