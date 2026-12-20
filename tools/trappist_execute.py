"""Non-redesign staging/launch adapter for the original Trappist Tour programs."""
import argparse,importlib.metadata,json,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import ROOT,MODELS,problem_path,load_json,write_json,sha256,check_sha,unique_run,execution_run_label
from trappist_tour import CHALLENGE,EVAL_SHA,audit_set,historical_comparison
from delivered_execution import compiler_environment
def stage(c,m,out):
    work=out/'algorithm';work.mkdir();prefix=m+'/algorithm/';staged=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        src=c/rel;check_sha(src,row['sha256']);dest=work/rel[len(prefix):];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
        if src.suffix in {'.py','.cpp','.h','.hpp'}:staged.append({'path':dest.relative_to(work).as_posix(),'sha256':row['sha256']})
    src=c/'problem/trappist_tour_udp.py';check_sha(src,EVAL_SHA)
    dest=work/('esa.py' if m=='chatgpt' else 'official/trappist_tour_udp.py');dest.parent.mkdir(exist_ok=True);shutil.copy2(src,dest)
    return work,staged
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('model',choices=MODELS);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--quick',action='store_true');p.add_argument('--procs',type=int,help='Worker limit (default: original 8 ChatGPT, 2 Claude)');p.add_argument('--compiler',default=os.environ.get('CXX','g++'));p.add_argument('--out',type=Path);p.add_argument('--prepare-only',action='store_true');a=p.parse_args(argv)
    m=a.model;procs=a.procs if a.procs is not None else (8 if m=='chatgpt' else 2)
    if procs<1:p.error('Positive worker count required')
    c=problem_path(CHALLENGE,a.problem);through='prepare' if a.prepare_only else 'full';out=unique_run(CHALLENGE,execution_run_label(m,a.quick,through),a.out,problem=a.problem)
    t0=time.time();program='optimize.py' if m=='chatgpt' else 'run.py'
    args=(['--threads',str(procs)]+(['--quick'] if a.quick else [])) if m=='chatgpt' else (['--procs',str(procs)]+(['--smoke'] if a.quick else []))
    info=dict(schema_version=1,challenge=CHALLENGE,problem_id=a.problem,model=m,scope='original LLM-delivered fresh-data entry point',execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='not_established',status='running',quick=a.quick,through=through,settings={'entrypoint':program,'delivered_arguments':args},historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256={'evaluator':EVAL_SHA},environment={'python':sys.version,'platform':platform.platform(),'packages':{}})
    for name in ('pykep','pygmo','numpy','scipy','numba','matplotlib'):
        try:info['environment']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:info['environment']['packages'][name]=None
    code=2
    try:
        work,info['staged_algorithm_sources']=stage(c,m,out)
        env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLBACKEND='Agg')
        if m=='chatgpt':
            env2,info['compiler_adapter']=compiler_environment(out,a.compiler)
            env2.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLBACKEND='Agg',CXX=str(out/'compiler-bin/g++'));env=env2
        info['preparation_seconds']=time.time()-t0
        if a.prepare_only:info['status']='prepared';code=0
        else:
            if sys.platform=='win32' and m=='chatgpt':raise RuntimeError('Original ChatGPT program uses POSIX fork and a shared library. Use Linux/WSL or compatible macOS.')
            from trappist_tour import load_official
            load_official(c)
            print('Executing original',program,*args,flush=True);print('Program log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:
                subprocess.run([sys.executable,str(work/program),*args],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            result_file=work/'results'/('best.json' if m=='chatgpt' else 'submission.json')
            shutil.copy2(result_file,out/'solution.json')
            info['solution_sha256']=sha256(out/'solution.json')
            info['result']=audit_set(c,load_json(out/'solution.json'))
            info['comparison']=historical_comparison(info['result'],load_json(c/m/'metadata.json'))
            info['status']='completed_full' if info['result']['feasible'] else 'infeasible_set';code=0 if info['result']['feasible'] and info['result']['aggregation_matches'] else 2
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
