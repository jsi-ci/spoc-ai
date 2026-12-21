"""Run Claude's delivered solve.py commands, with a portable log directory."""
import argparse,csv,math,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from interferometric import CID,IDS,input_hashes,audit_vector,comparison
OFFICIAL={'tiny':'tiny_dro.py','dro':'large_dro.py','halo':'large_halo.py'}

def portable_finalize(source):
    # Retain exact original source; only redirect the historical absolute paths
    # inside the staged working copy.
    return source.replace("'/home/claude/spoc3/code'","__import__('os').path.dirname(__file__)").replace("'/home/claude/spoc3/logs/official_evals.jsonl'","os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs', 'official_evals.jsonl')").replace("'/home/claude/spoc3/logs'","os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['claude']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--quick',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;c=problem_path(CID,pid);out=unique_run(CID,'claude-quick' if a.quick else 'claude-full',a.out,problem=pid);start=time.monotonic();rc=1
    d=dict(schema_version=1,challenge=CID,problem_id=pid,model='claude',status='running',quick=a.quick,through='full',execution_kind='delivered_entrypoint',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform()))
    try:
        import heyoka,numpy,scipy,pygmo
        if heyoka.__version__!='3.2.0':raise RuntimeError('Install the official reference environment.')
        d['environment'].update(heyoka=heyoka.__version__,numpy=numpy.__version__,scipy=scipy.__version__,pygmo=pygmo.__version__,compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0])
        work=out/'source';code=work/'code';code.mkdir(parents=True);(work/'official').mkdir()
        copied=[];prefix='claude/algorithm/'
        for row in load_json(c/'provenance-manifest.json')['files']:
            rel=row['repository_path']
            if not rel.startswith(prefix):continue
            name=rel[len(prefix):];src=c/rel;check_sha(src,row['sha256'])
            dst=(work/'official' if name=='submission_helper.py' else code)/name;shutil.copy2(src,dst);copied.append(dict(path=name,sha256=row['sha256']))
        d['staged_algorithm_sources']=copied
        f=code/'finalize.py';f.write_text(portable_finalize(f.read_text()));d['portable_finalize_sha256']=sha256(f)
        shutil.copy2(c/'official'/f'{IDS[pid]}.py',work/'official'/OFFICIAL[pid])
        env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
        base=[sys.executable,str(code/'solve.py'),'--problem',pid]
        if pid=='tiny':
            commands=[('sa-seed1',base+['--method','sa','--seconds','2' if a.quick else '10','--seeds','1','--T0','2','--T1','0.05','--lam','0.1'])]
        else:
            settings=['--method','pt','--Tmin','0.4' if pid=='dro' else '0.6','--Tmax','2.5' if pid=='dro' else '5','--nrep','10' if pid=='dro' else '12','--lam','0.05' if pid=='dro' else '0.02']
            commands=[('pt-seed61',base+settings+['--seconds','2' if a.quick else '1200','--seeds','61']),('pt-seed71',base+settings+['--seconds','2' if a.quick else '2100','--seeds','71','--init',f'work/{pid}_solve_s61.txt','--keep-best'])]
        d['stages']=[]
        print('Executing original documented search; log:',out/'program.log',flush=True)
        for stage,cmd in commands:
            t=time.monotonic()
            with (out/'program.log').open('a') as log:subprocess.run(cmd,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            generated=load_json(work/'results'/f'{pid}_best.json')
            d['stages'].append(dict(stage=stage,command=cmd[2:],elapsed_seconds=time.monotonic()-t,retained_fitness=generated['fitness'],regenerated_initial_state=stage=='pt-seed71'))
        x=generated['x'];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
        d['result']=audit_vector(c,x);d['comparison']=comparison(c,d['result'],x,model='claude')
        good=d['result']['aggregation_matches'] and d['result']['feasible'] and math.isclose(d['result']['official_fitness'],generated['fitness'],abs_tol=1e-14,rel_tol=0)
        d['status']='completed_full' if good else 'verification_failed';rc=0 if good else 1
        write_json(out/'stage-summary.json',d['stages'])
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for n in ('run.json','solution.json','stage-summary.json','diagnostics.txt'):
                if (out/n).is_file():z.write(out/n,n)
        print_run_report(out)
    return rc
