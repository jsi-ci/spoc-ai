"""Fresh execution of Claude's unchanged delivered KTTSP shell entrypoints."""
import argparse,csv,importlib.metadata,math,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from kttsp import CID,IDS,input_hashes,audit_vector,summary,comparison


def stage(c,out):
    work=out/'source';work.mkdir();sources=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if not rel.startswith('claude/algorithm/'):continue
        dest=rel.removeprefix('claude/algorithm/')
        check_sha(c/rel,row['sha256']);target=work/dest;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(c/rel,target);sources.append(dict(path=dest,sha256=row['sha256']))
    return work,sources


def convergence(work,pid,dest,start_epoch):
    """Merge NEW original per-process records using their recorded .t0 markers."""
    records=[];missing=0
    for log in sorted((work/'logs').glob(pid+'_evaluations*.csv')):
        timer=Path(str(log)+'.t0')
        if not timer.is_file():missing+=1;continue
        offset=float(timer.read_text())-start_epoch
        with log.open(newline='') as f:
            for r in csv.DictReader(f):
                records.append((offset+float(r['elapsed_s']),log.name,int(r['eval_no']),r))
    records.sort(key=lambda t:t[:3])
    best=math.inf;valid=0
    with dest.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness','method'])
        for i,(elapsed,source,ev,r) in enumerate(records,1):
            if r['feasible']=='1' and r['physically_valid']=='1':
                valid+=1;v=float(r['score_days'])
                if v<best:best=v;w.writerow([i,max(0,elapsed),v,source+': '+r['method']])
    return dict(total=len(records),valid=valid,best=best if valid else None,missing_clock_files=missing,
        scope='Original per-process complete-tour logs; scores rounded to nine decimal places. Not every surrogate move or candidate is scored.')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['claude']);p.add_argument('--problem',required=True,choices=IDS);p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;c=problem_path(CID,pid);out=unique_run(CID,'claude-full'+('-prepare' if a.prepare_only else ''),a.out,problem=pid);start=time.monotonic()
    cmd=['sh','run_'+pid+'.sh']
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='claude',status='running',quick=False,
        through='prepare' if a.prepare_only else 'full',execution_kind='delivered_entrypoint',
        historical_winning_run_reconstruction='not_established',historical_search_inputs_used=False,original_solution_used_as_search_input=False,
        input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[],settings=dict(command=cmd))
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out)
        for f in (work/'src').glob('*.py'):
            compile(f.read_text(),str(f),'exec')
        for script in work.glob('run_*.sh'):subprocess.run(['sh','-n',str(script)],check=True)
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            import pykep
            if pykep.version!='2.6.4':raise RuntimeError('Activate the PyKEP 2.6.4 Conda environment.')
            for name in ('numpy','numba','llvmlite','scipy','matplotlib'):
                d['environment']['packages'][name]=importlib.metadata.version(name)
            d['environment']['packages']['pykep']=pykep.version
            env=os.environ.copy()
            for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
            env['MPLBACKEND']='Agg'
            print('Executing original entrypoint:', ' '.join(cmd), '; log:',out/'program.log',flush=True)
            epoch=time.time();t=time.monotonic()
            with (out/'program.log').open('w') as log:
                proc=subprocess.run(cmd,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
            d['stages'].append(dict(stage='original_pipeline',command=cmd,elapsed_seconds=time.monotonic()-t,returncode=proc.returncode));proc.check_returncode()
            delivered=load_json(work/'solutions'/f'{pid}.json');x=delivered['decisionVector'];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            r=audit_vector(c,x);d['result']=summary(r);d['comparison']=comparison(c,r,x,'claude')
            from kttsp_physical import audit
            physical=audit(c,x);physical.pop('transfers');d['physical_verification']=physical
            d['delivered_fitness_matches']=delivered['score']==r['official_fitness']
            d['logged_evaluations']=convergence(work,pid,out/'convergence.csv',epoch)
            logged=d['logged_evaluations']['best'];d['logged_best_agrees']=logged is not None and abs(logged-r['official_fitness'])<=5.1e-10
            rc=0 if r['feasible'] and physical['physical_feasible'] and d['delivered_fitness_matches'] and d['logged_best_agrees'] else 1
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
