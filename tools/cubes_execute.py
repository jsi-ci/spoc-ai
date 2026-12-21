"""Execute ChatGPT's original Programmable Cubes driver with official problem data."""
import argparse,csv,importlib.metadata,platform,shutil,subprocess,sys,time,zipfile,os
from pathlib import Path
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from programmable_cubes import CID,NAMES,FINAL_ROUNDS,input_hashes,audit_vector,comparison,compact

def stage(c,out):
    work=out/'source';work.mkdir()
    manifest=load_json(c/'provenance-manifest.json');sources=[]
    prefix='chatgpt/algorithm/'
    for row in manifest['files']:
        rel=row['repository_path']
        if rel.startswith(prefix):target=rel[len(prefix):]
        elif rel.startswith('official/'):target=rel
        else:continue
        p=c/rel;check_sha(p,row['sha256']);q=work/target;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
        if rel.startswith(prefix) and q.suffix in {'.py','.cpp','.c','.hpp','.h'}:sources.append(dict(path=target,sha256=row['sha256']))
    return work,sources
def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    if len(args)>1 and args[1]=='claude':
        from cubes_claude_execute import main as claude_main
        return claude_main(args)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=NAMES,required=True)
    mode=p.add_mutually_exclusive_group();mode.add_argument('--prepare-only',action='store_true');mode.add_argument('--decisive',action='store_true',help='Optional historical final refinement from a saved already-optimized path; not fresh execution.')
    p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;c=problem_path(CID,pid);through='decisive' if a.decisive else ('prepare' if a.prepare_only else 'full')
    label='chatgpt-'+('decisive' if a.decisive else 'full-prepare' if a.prepare_only else 'full')
    out=unique_run(CID,label,a.out,problem=pid);start=time.monotonic()
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='chatgpt',status='running',quick=False,through=through,execution_kind='archived_seed_final_refinement' if a.decisive else 'delivered_entrypoint',historical_winning_run_reconstruction='not_established',historical_search_inputs_used=a.decisive,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={name:importlib.metadata.version(name) for name in ('numpy','numba','llvmlite','scipy','matplotlib')}))
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out)
        seed=92084 if a.decisive else 1;rounds=FINAL_ROUNDS[pid] if a.decisive else 20
        args=[NAMES[pid],str(out/'solver/best'),'--seed',str(seed),'--rounds',str(rounds)]
        d['settings']=dict(entrypoint='optimize.py',seed=seed,rounds=rounds,construction_tries=4,archive_seed=a.decisive)
        if a.decisive:
            src=c/'chatgpt/evidence/final-stage-seed.json'
            m=load_json(c/'provenance-manifest.json');h=next(row['sha256'] for row in m['files'] if row['repository_path']=='chatgpt/evidence/final-stage-seed.json');check_sha(src,h)
            q=work/'seed.json';shutil.copy2(src,q);args+=['--warm',str(q)];d['historical_seed_sha256']=h
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            d['environment']['compiler']=subprocess.check_output([os.environ.get('CXX','g++'),'--version'],text=True).splitlines()[0]
            print('Executing original driver; log:',out/'program.log',flush=True)
            t=time.monotonic()
            with (out/'program.log').open('w') as log:
                subprocess.run([sys.executable,str(work/'optimize.py'),*args],cwd=work,stdout=log,stderr=subprocess.STDOUT,check=True)
            d['driver_wall_seconds']=time.monotonic()-t
            x=load_json(out/'solver/best.json');write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=audit_vector(c,x);d['comparison']=comparison(c,d['result']);d['same_command_sequence']=compact(x)==compact(load_json(c/'chatgpt/solution.json'))
            d['status']='completed_decisive' if a.decisive else 'completed_full';rc=0 if d['result']['feasible'] and d['result']['aggregation_matches'] else 1
            if rc:d['status']='verification_failed'
            # Raw evaluations remain locally available; a small incumbent history goes into the receipt.
            best=float('inf');n=0
            with (out/'solver/best.csv').open(newline='') as f,(out/'convergence.csv').open('w',newline='') as dest:
                w=csv.writer(dest);w.writerow(['elapsed_seconds','official_fitness','commands','typed_matches'])
                for row in csv.DictReader(f):
                    n+=1;v=float(row['score'])
                    if v<best:best=v;w.writerow([row['elapsed_s'],v,row['commands'],row['matched']])
            d['logged_evaluations']=n
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','convergence.csv','diagnostics.txt'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
