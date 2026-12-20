"""Fresh-data launcher for the original Mine the Belt programs; no search redesign."""
import argparse,importlib.metadata,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import MODELS,problem_path,load_json,write_json,sha256,check_sha,unique_run,execution_run_label
from mine_the_belt import CHALLENGE,EVAL_SHA,DATA_SHA,load_official,full_vector,audit_vector,summary,comparison
def stage(c,m,out):
    work=out/'algorithm';work.mkdir();prefix=m+'/algorithm/';staged=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        src=c/rel;check_sha(src,row['sha256']);dest=work/rel[len(prefix):];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
        if src.suffix in {'.py','.cpp','.h','.hpp'}:staged.append({'path':dest.relative_to(work).as_posix(),'sha256':row['sha256']})
    src=c/'problem/mine_the_belt_official.py';check_sha(src,EVAL_SHA);shutil.copy2(src,work/('official.py' if m=='chatgpt' else 'mine_the_belt_official.py'))
    src=c/'problem/data/spoc/mining/candidates.txt';check_sha(src,DATA_SHA);dest=work/'data/spoc/mining/candidates.txt';dest.parent.mkdir(parents=True);shutil.copy2(src,dest)
    return work,staged
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('model',choices=MODELS);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--quick',action='store_true');p.add_argument('--procs',type=int,help='Worker limit (default: original 6 ChatGPT, 2 Claude)');p.add_argument('--compiler',default=os.environ.get('CXX','g++'));p.add_argument('--out',type=Path);p.add_argument('--prepare-only',action='store_true');a=p.parse_args(argv)
    m=a.model;procs=a.procs if a.procs is not None else (6 if m=='chatgpt' else 2)
    if procs<1:p.error('Positive worker count required')
    c=problem_path(CHALLENGE,a.problem);through='prepare' if a.prepare_only else 'full';out=unique_run(CHALLENGE,execution_run_label(m,a.quick,through),a.out,problem=a.problem)
    t0=time.time();args=(['--jobs',str(procs)] if m=='chatgpt' else ['--nproc',str(procs)])+(['--quick'] if a.quick else [])
    info=dict(schema_version=1,challenge=CHALLENGE,problem_id=a.problem,model=m,scope='original LLM-delivered fresh-data entry point',execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='not_established',status='running',quick=a.quick,through=through,settings={'entrypoint':'solve.py','delivered_arguments':args},historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256={'evaluator':EVAL_SHA,'candidate_database':DATA_SHA},environment={'python':sys.version,'platform':platform.platform(),'packages':{}})
    for name in ('pykep','numpy','scipy','numba','llvmlite','matplotlib'):
        try:info['environment']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:info['environment']['packages'][name]=None
    code=2
    try:
        work,info['staged_algorithm_sources']=stage(c,m,out)
        env=os.environ.copy();env['MPLBACKEND']='Agg'
        if m=='chatgpt':
            if sys.platform=='win32' and not a.prepare_only:raise RuntimeError('Original ChatGPT uses POSIX file locking and OpenMP; use Linux or WSL.')
            if not a.prepare_only:
                exe=shutil.which(a.compiler)
                if not exe:raise FileNotFoundError(f'Compiler not found: {a.compiler}; GCC with OpenMP required')
                env['CXX']=str(Path(exe).absolute());info['environment']['compiler']=subprocess.check_output([exe,'--version'],text=True).splitlines()[0]
        else:
            # Isolate all original-program input/output/cache paths; the quick
            # switch itself chooses MTB_MMIN in the original solve.py.
            env.pop('MTB_MMIN',None)
            env.update(MTB_DATA=str(work/'data/spoc/mining/candidates.txt'),MTB_CACHE=str(work/'cache'),MTB_OUT=str(work/'out'),NUMBA_NUM_THREADS=str(procs),OPENBLAS_NUM_THREADS='1')
            info['environment']['numba_threads']=procs;info['environment']['openblas_threads']=1
        info['preparation_seconds']=time.time()-t0
        if a.prepare_only:info['status']='prepared';code=0
        else:
            off=load_official(c)
            if info['environment']['packages']['pykep'] is None:
                info['environment']['packages']['pykep']=getattr(off.pk,'__version__',None)
            print('Executing original solve.py',*args,flush=True);print('Program log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:
                subprocess.run([sys.executable,str(work/'solve.py'),*args],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            result_file=work/('new_run/best.json' if m=='chatgpt' else 'out/best_solution_submission_format.json')
            vector=full_vector(load_json(result_file),off).tolist();write_json(out/'solution.json',vector)
            info['solution_sha256']=sha256(out/'solution.json')
            r=audit_vector(c,vector);info['result']=summary(r)
            info['comparison']=comparison(r,load_json(c/m/'metadata.json'),vector,load_json(c/m/'solution.json'))
            info['status']='completed_full' if r['feasible'] else 'infeasible_route';code=0 if r['feasible'] else 2
    except (Exception,KeyboardInterrupt) as e:
        info.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}')
        print(info['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        info['elapsed_wall_seconds']=time.time()-t0;write_json(out/'run.json',info)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for n in ('run.json','solution.json','diagnostics.txt'):
                if (out/n).is_file():z.write(out/n,n)
        print('Run report:',out/'run-report.zip',flush=True)
    return code
if __name__=='__main__':sys.exit(main())
