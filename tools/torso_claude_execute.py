"""Execute Claude's original cold-start Torso driver, with no search changes."""
import argparse,csv,importlib.metadata,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from torso import CID,IDS,input_hashes,audit_set,comparison

def stage(c,out):
    work=out/'source';work.mkdir();sources=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('claude/algorithm/'):
            dest=rel.removeprefix('claude/algorithm/');sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel==f'official/{c.name}.py':dest=f'official_eval/evaluator_{c.name}.py'
        elif rel=='official/LICENSE':dest='official_eval/LICENSE_SpOC3'
        elif rel.startswith('official/data/'):dest=rel.replace('official/','official_eval/',1)
        else:continue
        source=c/rel;check_sha(source,row['sha256']);target=work/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    return work,sources

def settings(pid,quick):
    # Small's documented clean-repeat command is 60 s; the fixed initial phase
    # runs to completion even if it exceeds the wall-clock request.
    seconds=60 if pid=='small' or quick else 3600
    return ['src/run_small.py',str(seconds),'1'] if pid=='small' else ['src/optimize.py',pid,str(seconds),'1']

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['claude']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--quick',action='store_true',help='Medium/Large: the documented clean-copy 60 s run instead of the 3600 s README command');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem
    if a.quick and pid=='small':p.error('Small already uses the original 60 s clean-repeat command.')
    c=problem_path(CID,pid);out=unique_run(CID,'claude-quick' if a.quick else 'claude-full',a.out,problem=pid);start=time.monotonic();rc=1
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='claude',status='running',quick=a.quick,through='full',execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='small_clean_repeat' if pid=='small' else 'not_established',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[])
    try:
        work,d['staged_algorithm_sources']=stage(c,out)
        for name in ('torch','pygmo','numpy','scipy','matplotlib','loguru','networkx','numba','llvmlite'):
            d['environment']['packages'][name]=importlib.metadata.version(name)
        env=os.environ.copy()
        for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):env[k]='1'
        env['MPLBACKEND']='Agg'
        cmds=[('search',settings(pid,a.quick)),('assemble',['src/official_check.py',pid])]
        d['settings']=dict(commands=[args for _,args in cmds],problem=pid)
        with (out/'program.log').open('w') as log:
            for name,args in cmds:
                print('Executing original stage:',name,'; log:',out/'program.log',flush=True)
                t=time.monotonic()
                proc=subprocess.run([sys.executable,*args],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
                d['stages'].append(dict(stage=name,command=args,elapsed_seconds=time.monotonic()-t,returncode=proc.returncode));proc.check_returncode()
        solver=work/pid;payload=load_json(solver/f'submission_{pid}-graph.json')
        shutil.copy2(solver/f'submission_{pid}-graph.json',out/'solution.json');d['solution_sha256']=sha256(out/'solution.json')
        r=audit_set(c,payload);d['result']=r;d['comparison']=comparison(c,r,payload,model='claude')
        delivered=load_json(solver/'official_scores.json');d['delivered_verification_matches']=delivered['official_score']==r['official_fitness'] and delivered['width_threshold_pairs']==r['fitness_pairs']
        rows=list(csv.DictReader((work/'runs'/pid/'evaluations.csv').open()))
        d['logged_order_count']=len(rows);d['reported_rotation_count']=sum(int(row['move_evaluations']) for row in rows)
        with (out/'convergence.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','fitness','method']);w.writerows((row['eval_id'],row['elapsed_s'],row['archive_score_after'],row['method']) for row in rows)
        rc=0 if r['feasible'] and r['aggregation_matches'] and d['delivered_verification_matches'] else 1
        d['status']='completed_full' if rc==0 else 'verification_failed'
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
