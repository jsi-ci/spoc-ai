"""Run unchanged delivered Torso generators, with fresh Medium regional cache generation."""
import argparse,collections,csv,importlib.metadata,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import ROOT,problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from torso import CID,IDS,input_hashes,cache_hashes,audit_set,comparison

def stage(c,out,cached=False):
    work=out/'source';work.mkdir();sources=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('chatgpt/algorithm/'):
            dest=rel.removeprefix('chatgpt/algorithm/')
            sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel.startswith('official/'):dest=rel
        elif cached and rel.startswith('chatgpt/evidence/caches/'):dest=rel.removeprefix('chatgpt/evidence/caches/')
        else:continue
        check_sha(c/rel,row['sha256']);target=work/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,target)
    return work,sources

def cache_summary(c,work):
    result={}
    for rel,h in cache_hashes(c).items():
        target=work/rel.removeprefix('chatgpt/evidence/caches/')
        result[rel]=dict(archived_sha256=h,generated_sha256=sha256(target) if target.is_file() else None)
    return dict(files=result,all_bytes_match=all(e['archived_sha256']==e['generated_sha256'] for e in result.values()))

def history(path,dest):
    counts=collections.Counter();best=float('inf')
    with path.open(newline='') as f,dest.open('w',newline='') as o:
        w=csv.writer(o);w.writerow(['evaluation','elapsed_seconds','official_fitness','stage'])
        for row in csv.DictReader(f):
            stage=row['stage'];counts[stage]+=1
            if stage in ('population','verified'):
                score=float(row['score'])
                if score<best or stage=='verified':
                    w.writerow([row['evaluation'],row['elapsed_s'],score,stage]);best=min(best,score)
    return dict(counts)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--cached',action='store_true',help='Medium only: conditional assembly from the original optimized caches');p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem
    if a.cached and pid!='medium':p.error('--cached is only meaningful for Medium')
    c=problem_path(CID,pid);through='prepare' if a.prepare_only else 'full';label='chatgpt-cached' if a.cached else 'chatgpt-full';out=unique_run(CID,label+('-prepare' if a.prepare_only else ''),a.out,problem=pid);start=time.monotonic()
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='chatgpt',status='running',quick=False,through=through,execution_kind='conditional_cached_assembly' if a.cached else 'delivered_entrypoint',historical_winning_run_reconstruction='not_established',historical_search_inputs_used=a.cached,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[])
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out,a.cached)
        for name in ('torch','pygmo','numpy','scipy','matplotlib','loguru','networkx','igraph'):
            try:d['environment']['packages'][name]=importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:d['environment']['packages'][name]=None
        env=os.environ.copy()
        for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
        env['MPLBACKEND']='Agg';env['TORSO_RESULTS']=str(out/'solver')
        # Startup logs and solver output are all preserved outside the compact receipt.
        stages=[(name,[name+'.py']) for name in ('medium_core','refine','relax','cutsearch')] if pid=='medium' and not a.cached else []
        stages.append(('assemble',['optimize.py',pid,'--verify']))
        d['settings']=dict(commands=[args for _,args in stages],problem=pid)
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            if pid=='medium' and not a.cached:d['environment']['compiler']=subprocess.check_output(['g++','--version'],text=True).splitlines()[0]
            with (out/'program.log').open('w') as log:
                for name,args in stages:
                    print('Executing original stage:',name,'; log:',out/'program.log',flush=True)
                    t=time.monotonic()
                    proc=subprocess.run([sys.executable,*args],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
                    d['stages'].append(dict(stage=name,command=args,elapsed_seconds=time.monotonic()-t,returncode=proc.returncode))
                    proc.check_returncode()
            if pid=='medium':d['cache_summary']=cache_summary(c,work)
            solver=out/'solver'/pid;payload=load_json(solver/'solution.json')
            shutil.copy2(solver/'solution.json',out/'solution.json');d['solution_sha256']=sha256(out/'solution.json')
            r=audit_set(c,payload);d['result']=r;d['comparison']=comparison(c,r,payload)
            d['logged_stage_counts']=history(solver/'evaluations.csv',out/'convergence.csv')
            delivered=load_json(solver/'verification.json')
            d['delivered_verification_matches']=delivered['score']==r['official_fitness'] and delivered['fitness']==r['fitness_pairs']
            rc=0 if r['feasible'] and r['aggregation_matches'] and d['delivered_verification_matches'] else 1
            d['status']=('completed_conditional' if a.cached else 'completed_full') if rc==0 else 'verification_failed'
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
