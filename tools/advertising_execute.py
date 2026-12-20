"""Execute original LLM advertising search or reconstruct the recorded selected branch."""
import argparse,csv,hashlib,importlib.metadata,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
from common import ROOT,problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from advertising import CID,input_hashes,historical_hashes,audit_vector,summary,comparison

def stage(c,out,conditional=False):
    work=out/'source';work.mkdir();sources=[]
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('chatgpt/algorithm/'):
            dest=rel.removeprefix('chatgpt/algorithm/');sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel.startswith('official/'):dest=rel.removeprefix('official/')
        elif conditional and rel.startswith('chatgpt/evidence/historical/') and rel.removeprefix('chatgpt/evidence/historical/') in ('models/lp28.npz','records/w28_13.txt','records/w28_14.txt','records/w28_16.txt'):
            dest=rel.removeprefix('chatgpt/evidence/historical/')
        else:continue
        check_sha(c/rel,row['sha256']);target=work/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,target)
    return work,sources
def array_hash(a):
    a=np.asarray(a);h=hashlib.sha256();h.update(str(a.shape).encode());h.update(a.dtype.str.encode());h.update(a.tobytes());return h.hexdigest()
def compare_generated(c,solver,mode):
    evidence=c/'chatgpt/evidence/historical';historical_hashes(c)
    result={'lp_origin':'archived_copy' if mode=='conditional' else 'regenerated'}
    original=np.load(evidence/'models/lp28.npz');fresh=np.load(solver/'lp28.npz')
    result['lp_arrays']={name:dict(archived_sha256=array_hash(original[name]),run_sha256=array_hash(fresh[name]),identical=np.array_equal(original[name],fresh[name]),max_absolute_difference=float(np.max(np.abs(original[name]-fresh[name])))) for name in ('rc','x','dual')}
    for seed,name in [(13,'w28_13.txt'),(14,'search.txt'),(16,'w28_16.txt')]:
        p=solver/f'seed28-{seed}.txt';q=solver/name
        if p.is_file():
            orig=evidence/f'partial/seed28-{seed}.txt'
            result[f'seed_{seed}']=dict(identical=np.array_equal(np.loadtxt(p,dtype=int),np.loadtxt(orig,dtype=int)),archived_sha256=sha256(orig),regenerated_sha256=sha256(p))
        if q.is_file() and mode!='conditional':
            orig=evidence/f'records/w28_{seed}.txt';paired=list(zip(q.read_text().splitlines(),orig.read_text().splitlines()))
            result[f'parent_{seed}']=dict(identical_proposal_rows=sum(a==b for a,b in paired),generated_rows=len(q.read_text().splitlines()),archived_rows=len(orig.read_text().splitlines()),matching_index_sets=sum(a.split()[5:]==b.split()[5:] for a,b in paired))
    if (solver/'refine.txt').is_file():
        orig=evidence/'records/s28_2.txt';q=solver/'refine.txt';paired=list(zip(q.read_text().splitlines(),orig.read_text().splitlines()))
        result['refinement']=dict(identical_proposal_rows=sum(a==b for a,b in paired),generated_rows=len(q.read_text().splitlines()),archived_rows=len(orig.read_text().splitlines()),matching_index_sets=sum(a.split()[5:]==b.split()[5:] for a,b in paired))
    return result

def history(paths,dest):
    rows=[]
    for stage_name,path in paths:
        for r in csv.DictReader(path.open()):
            rows.append(dict(stage=stage_name,elapsed_seconds=float(r['elapsed_seconds']),score=float(r['score']),mse=float(r['mse']),feasible=bool(int(r['feasible'])),spacecraft=int(r['spacecraft']),label=r['label']))
    rows.sort(key=lambda r:r['elapsed_seconds'])
    # Independent parent families have separate evaluation sequences, but one origin.
    best=(float('inf'),float('inf'))
    with dest.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['elapsed_seconds','official_fitness','mse','stage','label'])
        for r in rows:
            key=(r['score'],r['mse'])
            if key<best:
                best=key;w.writerow([r['elapsed_seconds'],*key,r['stage'],r['label']])
    return dict(total=len(rows),feasible=sum(r['feasible'] for r in rows),best_score=best[0],best_mse=best[1])

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['chatgpt']);p.add_argument('--problem',choices=['main'],default='main');mode=p.add_mutually_exclusive_group();mode.add_argument('--search-only',action='store_true',help='Only original documented fresh search (reprice/dive).');mode.add_argument('--conditional',action='store_true',help='Original final refinement from saved LP and optimized parent proposals.');p.add_argument('--prepare-only',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    mode='conditional' if a.conditional else 'search_only' if a.search_only else 'fresh_selected_chain'
    c=problem_path(CID,'main');through='prepare' if a.prepare_only else 'full';out=unique_run(CID,'chatgpt-'+('conditional' if a.conditional else 'full-search' if a.search_only else 'full')+('-prepare' if a.prepare_only else ''),a.out);start=time.monotonic()
    d=dict(schema_version=1,challenge=CID,problem_id='main',model='chatgpt',status='running',quick=False,through=through,execution_kind=mode,historical_winning_run_reconstruction='selected_branch_attempt' if mode=='fresh_selected_chain' else 'not_established',historical_search_inputs_used=a.conditional,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}),stages=[])
    rc=1
    try:
        work,d['staged_algorithm_sources']=stage(c,out,a.conditional)
        if a.conditional:
            d['historical_input_sha256']={rel:sha256(work/rel) for rel in ('models/lp28.npz','records/w28_13.txt','records/w28_14.txt','records/w28_16.txt')}
        for name in ('numpy','scipy','matplotlib','cloudpickle','heyoka'):d['environment']['packages'][name]=importlib.metadata.version(name)
        env=os.environ.copy()
        for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env[k]='1'
        env['MPLBACKEND']='Agg'
        d['environment']['compiler']=subprocess.check_output([os.environ.get('CXX','g++'),'--version'],text=True).splitlines()[0]
        solver=out/'solver'
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            if a.conditional:
                stages=[('original_refine',[sys.executable,str(work/'solve.py'),'refine','--out',str(solver)])]
            else:
                stages=[(name,[sys.executable,str(ROOT/'tools/advertising_chain.py'),name,str(work),str(solver)]+(['--search-only'] if a.search_only else [])) for name in (['prepare','dive','search'] if a.search_only else ['prepare','dive','search','refine'])]
                d['orchestration_sha256']=sha256(ROOT/'tools/advertising_chain.py')
                d['settings']=dict(fleet=28,lp_screening_threshold=28,parent_configs=[dict(seed=seed,pool_size=size,rounds=24,steps=steps) for seed,size,steps in ([(14,10300,60000)] if a.search_only else [(13,14500,55000),(14,10300,60000),(16,2600,85000)])],refinement=dict(seed=2,rounds=36,steps=40000,parent_rows=[7,20,3],extra_sweeps=25,radius=5,extra_seed=12) if not a.search_only else None,lp_dive=dict(width=1300,steps=21),stage_process_isolation=True)
            with (out/'program.log').open('w') as log:
                for name,args in stages:
                    print('Executing:',name,'; log:',out/'program.log',flush=True)
                    t=time.monotonic();proc=subprocess.run(args,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
                    d['stages'].append(dict(stage=name,elapsed_seconds=time.monotonic()-t,returncode=proc.returncode));proc.check_returncode()
            paths=[('original_refine' if a.conditional else 'parents',solver/'evaluations.csv')]
            candidates=[solver/'best_x.json']
            if mode=='fresh_selected_chain':
                paths.append(('selected_refinement',solver/'selected-refinement/evaluations.csv'))
                candidates.append(solver/'selected-refinement/best_x.json')
            evaluated=[(load_json(path),audit_vector(c,load_json(path))) for path in candidates]
            x,r=min(evaluated,key=lambda k:(k[1]['official_fitness'],k[1]['mse']))
            write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=summary(r);d['comparison']=comparison(c,r,x)
            d['logged_evaluations']=history(paths,out/'convergence.csv')
            d['regenerated_inputs_comparison']=compare_generated(c,solver,mode)
            d['generated_inputs_are_fresh']=not a.conditional
            rc=0 if r['feasible'] and r['score_agrees'] and r['mse_agrees'] and r['fleet_count_matches'] else 1
            d['status']=('completed_conditional' if a.conditional else 'completed_full') if rc==0 else 'completed_no_feasible_solution'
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
