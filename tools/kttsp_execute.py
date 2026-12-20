"""Execute the original tuned KTTSP launcher from new official-data-only staging."""
import argparse,csv,importlib.metadata,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import ROOT,problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from kttsp import CID,IDS,input_hashes,audit_vector,summary,comparison

def stage(c,out):
    work=out/'source';work.mkdir();sources=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('chatgpt/algorithm/'):
            dest=rel.removeprefix('chatgpt/algorithm/');sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel.startswith('official/'):dest='esa_sources/'+rel.removeprefix('official/')
        else:continue
        check_sha(c/rel,row['sha256']);target=work/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,target)
    return work,sources
def convergence(path,dest):
    best=float('inf');n=0;valid=0
    with path.open(newline='') as f,dest.open('w',newline='') as o:
        w=csv.writer(o);w.writerow(['evaluation','elapsed_seconds','official_fitness','method'])
        for r in csv.DictReader(f):
            n+=1
            if int(r['valid']):
                valid+=1;v=float(r['score_days'])
                if v<best:best=v;w.writerow([r['evaluation'],r['elapsed_seconds'],v,r['method']])
    return dict(total=n,valid=valid,best=best if valid else None)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;c=problem_path(CID,pid);through='prepare' if a.prepare_only else 'full';out=unique_run(CID,'chatgpt-full'+('-prepare' if a.prepare_only else ''),a.out,problem=pid);start=time.monotonic()
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='chatgpt',status='running',quick=False,through=through,execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='not_established',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[])
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out)
        for name in ('numpy','scipy','matplotlib'):
            d['environment']['packages'][name]=importlib.metadata.version(name)
        import pykep
        if pykep.version!='2.6.4':raise RuntimeError('Activate PyKEP 2.6.4 environment.')
        d['environment']['packages']['pykep']=pykep.version
        env=os.environ.copy()
        for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
        env['MPLBACKEND']='Agg';env['KTTSP_OUT']=str(out/'solver')
        stages=[('build',['make','-j2']),('search',[sys.executable,'solve.py',pid])]
        d['settings']=dict(commands=[['make','-j2'],['python','solve.py',pid]],problem=pid)
        d['environment']['compiler']=subprocess.check_output([os.environ.get('CXX','g++'),'--version'],text=True).splitlines()[0]
        with (out/'program.log').open('w') as log:
            for name,args in stages[:1] if a.prepare_only else stages:
                print('Executing original stage:',name,'; log:',out/'program.log',flush=True)
                t=time.monotonic();proc=subprocess.run(args,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
                d['stages'].append(dict(stage=name,command=['python',*args[1:]] if name=='search' else args,elapsed_seconds=time.monotonic()-t,returncode=proc.returncode));proc.check_returncode()
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            solver=out/'solver';delivered=load_json(solver/(pid+'.json'));x=delivered['x'];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            r=audit_vector(c,x);d['result']=summary(r);d['comparison']=comparison(c,r,x);d['delivered_fitness_matches']=delivered['fitness']==r['fitness_platform']
            d['logged_evaluations']=convergence(solver/(pid+'.csv'),out/'convergence.csv')
            d['selected_evaluation']=delivered['evaluation'];d['selected_method']=delivered['method']
            rc=0 if r['feasible'] and d['delivered_fitness_matches'] and d['logged_evaluations']['best']==r['official_fitness'] else 1;d['status']='completed_full' if rc==0 else 'verification_failed'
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
