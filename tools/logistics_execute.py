"""Execute unchanged Luna Tomato Logistics entry points in fresh isolated folders."""
import argparse,csv,gzip,hashlib,importlib.metadata,itertools,json,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
from common import ROOT,problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from logistics import CID,IDS,input_hashes,historical_hashes,audit_vector,trajectory_arithmetic,summary,comparison

def stage(c,out,conditional=False):
    work=out/'source';work.mkdir();sources=[];historical={}
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('chatgpt/algorithm/'):
            dest=rel.removeprefix('chatgpt/algorithm/');sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel.startswith('official/'):dest=rel
        elif conditional and rel.startswith('chatgpt/evidence/historical/trajectory/warm/'):
            dest=rel.removeprefix('chatgpt/evidence/historical/');historical[dest]=row['sha256']
        else:continue
        check_sha(c/rel,row['sha256']);p=work/dest;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,p)
    if conditional and c.name=='matching-i':
        archive=load_json(ROOT/'challenges'/CID/'original-archive-manifest-chatgpt.json')['files']
        row=next(r for r in archive if r['archive_member'].endswith('/matching/matching-i.csv.gz'))
        src=ROOT/row['repository_path'];check_sha(src,row['sha256'])
        dest=work/'matching/matching-i.csv.gz'
        with gzip.open(src,'rt',newline='') as inp,dest.open('wb') as out_raw:
            with gzip.GzipFile(filename='',fileobj=out_raw,mode='wb',mtime=0) as out:
                for i,line in enumerate(itertools.islice(inp,5449)):
                    out.write(line.encode('utf-8'))
                if i!=5448:raise ValueError('Historical prefix truncated')
        historical['matching/matching-i.csv.gz']=sha256(dest)
    return work,sources,historical

def matching_log(path,dest,m):
    x=np.zeros(m,np.uint8);best=0.;best_x=None;n=0;rows=[]
    with gzip.open(path,'rt') as f:
        for i,row in enumerate(csv.DictReader(f),1):
            ids=np.fromstring(row['xor_previous_rows_0_based'],sep=' ',dtype=int)
            if np.any((ids<0)|(ids>=m)) or len(set(ids))!=len(ids) or int(row['evaluation'])!=i:raise ValueError('Invalid differential journal')
            x[ids]^=1;n=i
            score=float(row['score'])
            if score<best:
                best=score;best_x=x.copy();rows.append((n,float(row['elapsed_seconds']),score))
    with dest.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness']);w.writerows(rows)
    return dict(total=n,best_score=best,incumbent_records=len(rows)),best_x.tolist() if best_x is not None else None

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--conditional',action='store_true');p.add_argument('--prepare-only',action='store_true');p.add_argument('--time-limit',type=float,help='Optional elapsed seconds limit for the original subprocess; default has no time limit.');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;conditional=a.conditional
    if conditional and pid=='matching-ii':p.error('Matching II recipe is already a fresh execution.')
    if a.time_limit is not None and a.time_limit<=0:p.error('Positive time limit required.')
    c=problem_path(CID,pid);out=unique_run(CID,'chatgpt-'+('conditional' if conditional else 'full')+('-prepare' if a.prepare_only else ''),a.out,pid)
    mode=('conditional_prediversification_recipe' if pid=='matching-i' else 'conditional_warm_trajectory') if conditional else {'matching-i':'delivered_fresh_search','matching-ii':'delivered_fresh_recipe','trajectory-matching':'delivered_cold_trajectory'}[pid]
    start=time.monotonic();d=dict(schema_version=1,challenge=CID,problem_id=pid,model='chatgpt',status='running',quick=False,through='prepare' if a.prepare_only else 'full',execution_kind=mode,historical_winning_run_reconstruction='not_established',historical_search_inputs_used=conditional,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[],time_limit_seconds=a.time_limit)
    rc=1
    try:
        work,d['staged_algorithm_sources'],d['historical_input_sha256']=stage(c,out,conditional)
        for name in ('numpy','scipy')+ (('heyoka','cloudpickle') if pid=='trajectory-matching' else ()):
            d['environment']['packages'][name]=importlib.metadata.version(name)
        env=os.environ.copy()
        for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
        env['MPLBACKEND']='Agg';env['PYTHONPATH']=str(work)+os.pathsep+env.get('PYTHONPATH','')
        if pid!='trajectory-matching':d['environment']['compiler']=subprocess.check_output(['g++','--version'],text=True).splitlines()[0]
        if conditional and pid=='matching-i':
            row=next(r for r in load_json(ROOT/'challenges'/CID/'original-archive-manifest-chatgpt.json')['files'] if r['archive_member'].endswith('/matching/matching-i.csv.gz'))
            d['historical_prefix']={'original_log_sha256':row['sha256'],'first_evaluation':1,'last_evaluation':5448,'prefix_sha256':d['historical_input_sha256']['matching/matching-i.csv.gz']}
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            if pid.startswith('matching'):
                key=pid.split('-')[-1]
                args=[sys.executable,'matching/solve.py',key,'--tag','repository']
                args+=['--recipe'] if conditional or key=='ii' else ['--trials','50','--seed','41']
                stages=[('original_matching_search',args)]
            else:
                stages=[] if conditional else [('regenerate_pairing',[sys.executable,'-m','trajectory.pairs'])]
                stages.append(('original_warm_trajectory' if conditional else 'original_cold_trajectory',[sys.executable,'-m','trajectory.run','warm' if conditional else 'cold','--iterations','11','--directory',str(out/'solver')]))
            with (out/'program.log').open('w') as log:
                for name,args in stages:
                    print('Executing:',name,'; log:',out/'program.log',flush=True)
                    t=time.monotonic();remaining=None if a.time_limit is None else max(.01,a.time_limit-(t-start))
                    try:proc=subprocess.run(args,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=remaining)
                    except subprocess.TimeoutExpired:
                        d['stages'].append(dict(stage=name,elapsed_seconds=time.monotonic()-t,returncode=None,timed_out=True));raise
                    d['stages'].append(dict(stage=name,elapsed_seconds=time.monotonic()-t,returncode=proc.returncode));proc.check_returncode()
                    if name=='regenerate_pairing':
                        orig=c/'chatgpt/evidence/historical/trajectory/pairs.txt'
                        historical_hashes(c);d['regenerated_pairing_matches']=sha256(work/'trajectory/pairs.txt')==sha256(orig)
            if pid.startswith('matching'):
                base=work/'matching/results'/f'{key}-repository'
                x=load_json(base.with_suffix('.json'))[0]['decisionVector']
                r=summary(audit_vector(c,pid,x))
                d['logged_evaluations'],best=matching_log(base.with_suffix('.csv.gz'),out/'convergence.csv',len(x))
                if best!=x or d['logged_evaluations']['best_score']!=r['official_fitness']:raise RuntimeError('Returned vector does not match the journal incumbent')
            else:
                rows=list(csv.DictReader((out/'solver/evaluations.csv').open()))
                if len(rows)!=1:raise RuntimeError('Expected one complete official evaluation')
                x=load_json(out/'solver'/rows[0]['representation'])[0]['decisionVector']
                r=summary(trajectory_arithmetic(c,x));score=float(rows[0]['score'])
                r.update(official_fitness=score,feasible=bool(score<0 and r['all_nonnegative_delivery']),arithmetic_agrees=abs(score-r['arithmetic_fitness'])<1e-7)
                d['logged_evaluations']={'total':1,'best_score':score}
                d['official_score_source']='Unchanged original trajectory.score calling ESA fitness; use verify_run.py for independent full propagation.'
                with (out/'convergence.csv').open('w',newline='') as f:
                    w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness']);w.writerow([1,rows[0]['elapsed_s'],score])
            write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=r;d['comparison']=comparison(c,pid,r,x)
            rc=0 if r['feasible'] and r['arithmetic_agrees'] else 1
            d['status']=('completed_conditional' if conditional else 'completed_full') if rc==0 else 'completed_no_feasible_solution'
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='time_limit_reached' if isinstance(e,subprocess.TimeoutExpired) else 'failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','convergence.csv','diagnostics.txt'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
