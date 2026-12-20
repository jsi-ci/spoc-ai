"""Execute the unchanged original selected-chain driver, regenerating official matrices."""
import argparse,csv,importlib.metadata,itertools,platform,shutil,subprocess,sys,time,zipfile,os,math
from pathlib import Path
import numpy as np
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from interferometric import CID,IDS,CHAINS,MATRIX_KEYS,input_hashes,audit_vector,comparison,array_hash,archived_matrix_hashes

def stage(c,out):
    work=out/'source';work.mkdir()
    manifest=load_json(c/'provenance-manifest.json');sources=[];prefix='chatgpt/algorithm/'
    for row in manifest['files']:
        rel=row['repository_path']
        if rel.startswith(prefix):target=rel[len(prefix):]
        elif rel.startswith('official/'):target=rel
        else:continue
        p=c/rel;check_sha(p,row['sha256']);q=work/target;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
        if rel.startswith(prefix):sources.append(dict(path=target,sha256=row['sha256']))
    return work,sources

def matrix_summary(c,work):
    info={}
    for key in ('dro','halo'):
        with np.load(work/(key+'.npz'),allow_pickle=False) as data:actual={k:array_hash(data[k]) for k in MATRIX_KEYS}
        expected=archived_matrix_hashes(c,key)
        info[key]=dict(regenerated_array_hashes=actual,archived_array_hashes=expected,all_used_arrays_match=actual==expected)
    return info

def chain_summary(pid,work,solver):
    manifest=load_json(work/'runs.json');stages=[]
    if pid=='tiny':
        r=load_json(solver/'tiny.json')
        return [dict(stage='tiny',seed=715,logged_evaluations=sum(1 for _ in csv.DictReader((solver/'tiny.csv').open())),best_fitness=r['score'],best_grid=r['grid'])]
    for sid in CHAINS[pid]:
        r=load_json(solver/(sid+'.best'));original=manifest[sid];meta=load_json(solver/(sid+'.meta'))
        stages.append(dict(stage=sid,seed=original['seed'],engine=original['engine'],logged_evaluations=meta['evaluations'],archived_logged_evaluations=original['evaluations'],best_fitness=r['score'],original_best_fitness=original['best_score'],best_grid=r['grid'],archived_best_grid_matches=r['grid']==original['best_grid'],first_stage_initial_grid_absent=(meta.get('initial') is None) if len(stages)==0 else None,best_evaluation=r['evaluation']))
    return stages

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;c=problem_path(CID,pid);through='prepare' if a.prepare_only else 'full';out=unique_run(CID,'chatgpt-full-prepare' if a.prepare_only else 'chatgpt-full',a.out,problem=pid);start=time.monotonic()
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='chatgpt',status='running',quick=False,through=through,execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='selected_successful_chain',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}))
    rc=1
    try:
        for name in ('heyoka','pygmo','numpy','scipy','matplotlib','Pillow'):
            # Conda-extracted heyoka may have no pip metadata; use its module version.
            if name=='heyoka':
                import heyoka
                d['environment']['packages'][name]=heyoka.__version__
                if heyoka.__version__!='3.2.0':raise RuntimeError('Install the original reference heyoka 3.2.0 environment.')
            else:d['environment']['packages'][name]=importlib.metadata.version(name)
        work,d['staged_algorithm_sources']=stage(c,out);solver=out/'solver'
        d['settings']=dict(entrypoint='run.py solve',problem=pid,selected_chain=CHAINS[pid],matrix_generation='run.py matrices all' if pid!='tiny' else 'direct official model in tiny.py')
        env=os.environ.copy()
        for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
        env['MPLBACKEND']='Agg'
        if pid!='tiny':
            d['environment']['compiler']=subprocess.check_output([os.environ.get('CXX','g++'),'--version'],text=True).splitlines()[0]
            print('Regenerating propagation matrices with ESA evaluator; log:',out/'program.log',flush=True)
            t=time.monotonic()
            with (out/'program.log').open('w') as log:
                subprocess.run([sys.executable,str(work/'run.py'),'matrices','all'],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            d['matrix_generation_seconds']=time.monotonic()-t;d['matrix_summary']=matrix_summary(c,work)
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            print('Executing original selected chain; log:',out/'program.log',flush=True)
            t=time.monotonic()
            with (out/'program.log').open('a') as log:
                subprocess.run([sys.executable,str(work/'run.py'),'solve',pid,'--out',str(solver)],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            d['driver_wall_seconds']=time.monotonic()-t
            delivered=load_json(solver/(pid+'.json'));x=delivered['decisionVector'];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=audit_vector(c,x);d['comparison']=comparison(c,d['result'],x)
            d['reported_grid_matches']=delivered['grid']==d['result']['grid']
            d['stages']=chain_summary(pid,work,solver);d['logged_search_evaluations']=sum(r['logged_evaluations'] for r in d['stages'])
            write_json(out/'stage-summary.json',d['stages'])
            rc=0 if d['result']['feasible'] and d['result']['aggregation_matches'] and d['reported_grid_matches'] and math.isclose(delivered['score'],d['result']['official_fitness'],rel_tol=0,abs_tol=1e-14) else 1
            d['status']='completed_full' if rc==0 else 'verification_failed'
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','stage-summary.json','diagnostics.txt'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
