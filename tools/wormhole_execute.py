"""Run the unchanged delivered fresh search; never seed it with the saved winner."""
import argparse,csv,shutil,subprocess,sys,time,platform,zipfile
from pathlib import Path
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from wormhole import CID,DB,data_root,input_hashes,audit_vector

def stage(c,out):
    work=out/'source';work.mkdir()
    manifest=load_json(c/'provenance-manifest.json');sources=[]
    prefix='chatgpt/algorithm/'
    for row in manifest['files']:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        p=c/rel;check_sha(p,row['sha256']);q=work/rel[len(prefix):];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
        if q.suffix in {'.py','.cpp','.c','.hpp','.h'}:sources.append(dict(path=rel[len(prefix):],sha256=row['sha256']))
    check_sha(c/'official/official.py',input_hashes()['evaluator']);shutil.copy2(c/'official/official.py',work/'official.py')
    check_sha(data_root()/DB,input_hashes()['database']);(work/DB).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(data_root()/DB,work/DB)
    return work,sources
def comparison(c,r):
    old=load_json(c/'chatgpt/metadata.json')['result']['official_fitness']
    return dict(archived_official_fitness=old,same_official_fitness=r['official_fitness']==old,official_fitness_difference=r['official_fitness']-old)
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    c=problem_path(CID,'main');out=unique_run(CID,'chatgpt-full-prepare' if a.prepare_only else 'chatgpt-full',a.out);start=time.monotonic()
    d=dict(schema_version=1,challenge=CID,problem_id='main',model='chatgpt',status='running',quick=False,through='prepare' if a.prepare_only else 'full',execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='not_established',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(),environment=dict(python=sys.version,platform=platform.platform()),settings=dict(entrypoint='optimize.py',seed=109,nodes=18000,price=0.06,cutoff=273.8))
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out)
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            print('Executing original search; log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:subprocess.run([sys.executable,str(work/'optimize.py'),'--output',str(out/'solver')],cwd=work,stdout=log,stderr=subprocess.STDOUT,check=True)
            x=load_json(out/'solver/best.json')[0]['decisionVector'];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=audit_vector(c,x);d['comparison']=comparison(c,d['result']);d['status']='completed_full' if d['result']['feasible'] else 'infeasible';rc=0 if d['result']['feasible'] else 1
            d['same_decision_vector']=x==load_json(c/'chatgpt/solution.json')
            shutil.copy2(out/'solver/evaluations.csv',out/'evaluations.csv')
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','evaluations.csv'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
