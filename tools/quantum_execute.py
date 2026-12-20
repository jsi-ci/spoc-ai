"""Launch original quantum constellation programs with fresh inputs (or conditional archived geometry)."""
import argparse,ast,importlib.metadata,json,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import MODELS,problem_path,load_json,write_json,sha256,check_sha,unique_run,execution_run_label
from quantum_constellations import CHALLENGE,EVAL_SHA,DATA_SHA,audit_set,comparison
from delivered_execution import compiler_environment
def stage(c,m,out,archived_seeds=False):
    work=out/'algorithm';work.mkdir();prefix=m+'/algorithm/';staged=[]
    manifest=load_json(c/'provenance-manifest.json')['files']
    for row in manifest:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        src=c/rel;check_sha(src,row['sha256']);dest=work/rel[len(prefix):];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
        if src.suffix in {'.py','.cpp','.c','.h','.hpp'}:staged.append({'path':dest.relative_to(work).as_posix(),'sha256':row['sha256']})
    src=c/'problem/constellations_udp.py';check_sha(src,EVAL_SHA);dest=work/('udp.py' if m=='chatgpt' else 'official/constellations_udp.py');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    src=c/'problem/data/spoc2/constellations/rovers.txt';check_sha(src,DATA_SHA);dest=work/('data/spoc2/constellations/rovers.txt' if m=='chatgpt' else 'official/data/spoc2/constellations/rovers.txt');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    if archived_seeds:
        rel='chatgpt/evidence/geometry/high.log';row=next(r for r in manifest if r['repository_path']==rel);check_sha(c/rel,row['sha256']);shutil.copy2(c/rel,work/'geometry/high.log')
    return work,staged
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('model',choices=MODELS);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--quick',action='store_true',help='Claude original documented short test (2 min, seed 5); ChatGPT has no quick mode');p.add_argument('--archived-seeds',action='store_true',help='ChatGPT conditional execution with original outer-orbit seed file');p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);p.add_argument('--compiler',default=None,help='Compiler executable (C++ for ChatGPT, C for Claude)');a=p.parse_args(argv)
    m=a.model
    if a.quick and m=='chatgpt':p.error('ChatGPT has no delivered quick configuration; use full or --prepare-only')
    if a.archived_seeds and m!='chatgpt':p.error('--archived-seeds is ChatGPT only')
    c=problem_path(CHALLENGE,a.problem);through='prepare' if a.prepare_only else 'full';label=execution_run_label(m,a.quick,through)+('-archived-seeds' if a.archived_seeds else '')
    out=unique_run(CHALLENGE,label,a.out,problem=a.problem);t=time.time()
    program='run.py' if m=='chatgpt' else 'optimize.py'
    args=['search','--out','experiment'] if m=='chatgpt' else ['--out','experiment','--minutes','2' if a.quick else '70','--seed','5' if a.quick else '2026','--workers','2']
    info=dict(schema_version=1,challenge=CHALLENGE,problem_id=a.problem,model=m,scope='original delivered program with '+('archived geometry seeds' if a.archived_seeds else 'fresh official data'),execution_kind='conditional_geometry_replay' if a.archived_seeds else 'delivered_entrypoint',historical_winning_run_reconstruction='not_established',status='running',quick=a.quick,through=through,settings={'entrypoint':program,'delivered_arguments':args,'regenerate_geometry_seeds':m=='chatgpt' and not a.archived_seeds},historical_search_inputs_used=a.archived_seeds,original_solution_used_as_search_input=False,input_sha256={'evaluator':EVAL_SHA,'rover_database':DATA_SHA},environment={'python':sys.version,'platform':platform.platform(),'packages':{}})
    for name in ('pykep','pygmo','numpy','scipy','sgp4','networkx','seaborn'):
        try:info['environment']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:info['environment']['packages'][name]=None
    code=2
    try:
        work,info['staged_algorithm_sources']=stage(c,m,out,a.archived_seeds);env=os.environ.copy()
        env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLBACKEND='Agg')
        if a.prepare_only:info['status']='prepared';code=0
        else:
            if sys.platform!='linux':raise RuntimeError('Original compiled optimizers use Linux x86-64 toolchains; use Linux or WSL 2.')
            if m=='chatgpt':
                env,info['compiler_adapter']=compiler_environment(out,a.compiler or os.environ.get('CXX','g++'));env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLBACKEND='Agg')
            else:
                exe=shutil.which(a.compiler or os.environ.get('CC','gcc'))
                if not exe:raise FileNotFoundError('GCC compiler missing')
                env['CC']=exe;info['environment']['compiler']=subprocess.check_output([exe,'--version'],text=True).splitlines()[0]
            print('Executing',m,program,*args,flush=True);print('Program log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:
                def run(cmd,stdout=log):
                    log.write('>> '+' '.join(map(str,cmd))+'\n');log.flush()
                    subprocess.run(cmd,cwd=work,env=env,stdout=stdout,stderr=log,check=True)
                if m=='chatgpt':
                    if not a.archived_seeds:
                        run(['g++','-Ofast','-march=native','-fPIC','-shared','geometry/geom_high.cpp','-o','geom_high.so'])
                        with (work/'geometry/high.log').open('w') as f:run([sys.executable,'-m','geometry.preselect'],stdout=f)
                    seed=work/'geometry/high.log';info['geometry_seed_sha256']=sha256(seed);info['original_geometry_seed_sha256']=sha256(c/'chatgpt/evidence/geometry/high.log');info['geometry_seed_bytes_match']=info['geometry_seed_sha256']==info['original_geometry_seed_sha256']
                    def seed_params(path):return [ast.literal_eval(line.split(' ',2)[2])[1] for line in path.read_text().splitlines() if line and line[0].isdigit()]
                    info['geometry_seed_parameters_match']=seed_params(seed)==seed_params(c/'chatgpt/evidence/geometry/high.log')
                    run([sys.executable,program,*args]);shutil.copy2(work/'experiment/best.json',out/'solution.json')
                else:
                    # ESA inputs are already present and hash-checked; the original setup only computes pos_m.npy.
                    run([sys.executable,'setup_official.py']);run([sys.executable,program,*args])
                    t0=(work/'experiment/t0.txt').read_text().strip()
                    run([sys.executable,'official_eval.py','experiment/solutions.npy','experiment/official_log.csv',t0,'final'])
                    import numpy as np
                    X=np.load(work/'experiment/solutions.npy')
                    if not np.all(X[:,10:]==np.rint(X[:,10:])):raise ValueError('Noninteger structure or rover value in delivered output')
                    doc=[dict(challenge='spoc-2-quantum-communications-constellations',problem='quantum-communications-constellations',decisionVector=[[float(v) for v in x[:10]]+[int(v) for v in x[10:]] for x in X])]
                    write_json(out/'solution.json',doc)
                    # Original merge reconstructs rover choices for the retained records; not search input.
                    run([sys.executable,'merge_logs.py','experiment'])
            info['solution_sha256']=sha256(out/'solution.json');info['result']=audit_set(c,load_json(out/'solution.json'),workers=4)
            info['comparison']=comparison(info['result'],load_json(c/m/'metadata.json'),load_json(out/'solution.json'),load_json(c/m/'solutions.json'))
            info['status']='completed_full' if info['result']['feasible'] and info['result']['aggregation_matches'] else 'infeasible_set';code=0 if info['status']=='completed_full' else 2
    except (Exception,KeyboardInterrupt) as e:
        info.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(info['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        info['elapsed_wall_seconds']=time.time()-t;write_json(out/'run.json',info)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for n in ('run.json','solution.json','diagnostics.txt'):
                if (out/n).is_file():z.write(out/n,n)
        print('Run report:',out/'run-report.zip',flush=True)
    return code
if __name__=='__main__':sys.exit(main())
