"""Run Claude's unchanged delivered advertising optimizer from official data."""
import argparse,csv,importlib.metadata,os,platform,shutil,subprocess,sys,time,zipfile,signal,math
from pathlib import Path
from common import ROOT,problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from advertising import CID,input_hashes,audit_vector,summary,comparison

def stage(c,out):
    work=out/'source';work.mkdir();sources=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('claude/algorithm/'):
            dest=rel.removeprefix('claude/algorithm/');sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel.startswith('official/'):
            # Both models received byte-identical ESA files under different names.
            dest='official/'+('lta_udp.py' if rel=='official/esa_udp.py' else rel.removeprefix('official/'))
        else:continue
        check_sha(c/rel,row['sha256']);target=work/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,target)
    return work,sources

def convergence(path,dest):
    rows=list(csv.DictReader(path.open()))
    # Queue arrival can reorder evaluations from concurrent workers.
    best=math.inf
    with dest.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness','mse','spacecraft'])
        for r in sorted(rows,key=lambda r:(float(r['elapsed_s']),int(r['evaluation']))):
            s=float(r['official_score'])
            if s<best:
                best=s;w.writerow([r['evaluation'],r['elapsed_s'],r['official_score'],r['official_mse'],r['spacecraft']])
    return dict(total=len(rows),feasible=sum(int(r['feasible']) for r in rows),best_score=best if rows else None)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['claude']);p.add_argument('--problem',choices=['main'],default='main')
    mode=p.add_mutually_exclusive_group();mode.add_argument('--quick',action='store_true',help='Reduce only original --time budget to 120 seconds');mode.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    c=problem_path(CID,'main');out=unique_run(CID,'claude-'+('quick' if a.quick else 'prepare' if a.prepare_only else 'full'),a.out)
    start=time.monotonic();budget=120 if a.quick else 2700
    d=dict(schema_version=1,challenge=CID,problem_id='main',model='claude',status='running',quick=a.quick,through='prepare' if a.prepare_only else 'full',execution_kind='delivered_entrypoint',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[],settings=dict(time_seconds=budget,workers=2,seed=1,k_min=28,k_start=32))
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out)
        for name in ('numpy','numba','llvmlite','highspy','heyoka','matplotlib','scipy'):d['environment']['packages'][name]=importlib.metadata.version(name)
        solver=out/'solver'
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            args=[sys.executable,'luna_opt.py','--official','official','--out',str(solver),'--time',str(budget),'--workers','2','--seed','1','--k-min','28']
            env=os.environ.copy();env['MPLBACKEND']='Agg'
            # Avoid BLAS oversubscription for the recorded two-worker configuration.
            for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
            print('Executing original delivered luna_opt.py; log:',out/'program.log',flush=True)
            t=time.monotonic()
            with (out/'program.log').open('w') as log:
                proc=subprocess.Popen(args,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=(os.name!='nt'))
                try:code=proc.wait()
                except KeyboardInterrupt:
                    if os.name!='nt':os.killpg(proc.pid,signal.SIGTERM)
                    else:proc.terminate()
                    proc.wait();raise
            d['stages'].append(dict(stage='original_luna_opt',command=args[1:],elapsed_seconds=time.monotonic()-t,returncode=code)); 
            if code!=0:raise subprocess.CalledProcessError(code,args)
            if (solver/'evaluations.csv').exists():d['logged_evaluations']=convergence(solver/'evaluations.csv',out/'convergence.csv')
            if not (solver/'best_solution.json').exists():
                d['status']='completed_no_feasible_solution'
            else:
                found=load_json(solver/'best_solution.json');x=found['decision_vector'];r=summary(audit_vector(c,x))
                write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json');d['result']=r;d['comparison']=comparison(c,r,x,model='claude')
                d['original_reported_score']=found['score'];d['original_reported_mse']=found['mse'];d['found_at_seconds']=found['found_at_s']
                good=r['feasible'] and r['mse_agrees'] and r['score_agrees'] and r['fleet_count_matches'] and r['official_fitness']==found['score'] and math.isclose(r['mse'],found['mse'],abs_tol=1e-12,rel_tol=0)
                rc=0 if good else 1;d['status']='completed_quick' if good and a.quick else 'completed_full' if good else 'verification_failed'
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

if __name__=='__main__':sys.exit(main())
