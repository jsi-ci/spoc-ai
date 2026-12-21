#!/usr/bin/env python3
"""Execute an original LLM-delivered fresh-data entry point, without redesigning it.

This runs the delivered program, not a reconstruction of undocumented historical trials.
"""
import argparse,csv,importlib.metadata,importlib.util,json,os,platform,subprocess,sys,time,zipfile
from pathlib import Path
from decimal import Decimal
from common import CHALLENGE,MODELS,challenge_path,load_json,write_json,sha256,unique_run,execution_run_label,print_run_report
from delivery_scheduling import audit_vector,EVAL_SHA,DATA_SHA
from delivered_execution import clean_stage,compiler_environment

def delivered_args(model,quick,procs):
    if model=='chatgpt':
        # The original solve.py implements fresh-data search. Full mode uses its defaults.
        return ['fresh']+(['--rounds','2','--orders','2','--seconds','5'] if quick else [])
    return ['--procs',str(procs)]+(['--quick'] if quick else [])

def convergence(out):
    path=out/'solver/history.csv'
    if not path.is_file():return 0
    best=float('inf');n=0
    with path.open(newline='') as f,(out/'convergence.csv').open('w',newline='') as dest:
        w=csv.writer(dest);w.writerow(['elapsed_seconds','official_fitness','stage','timestamp_semantics'])
        for r in csv.DictReader(f):
            v=float(r['score'])
            if int(r['feasible']) and v<best:
                best=v;n+=1;w.writerow([r['elapsed_seconds'],v,r['stage'],'evaluation completion (delivered logger)'])
    return n

def receipt(out,d):
    d['new_convergence_improvements']=convergence(out) if d['model']=='chatgpt' else 0
    if d['status']=='failed_or_interrupted' and (out/'program.log').is_file():
        with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));tail=f.read()
        (out/'diagnostics.txt').write_bytes(tail)
    write_json(out/'run.json',d)
    with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in ('run.json','solution.json','convergence.csv','stage-summary.json','diagnostics.txt'):
            if (out/name).is_file():z.write(out/name,name)

def main():
    if len(sys.argv)>1 and sys.argv[1]=='12-luna-tomato-logistics':
        if len(sys.argv)>2 and sys.argv[2]=='claude':
            from logistics_claude_execute import main
        else:
            from logistics_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='11-luna-tomato-advertising':
        if len(sys.argv)>2 and sys.argv[2]=='claude':
            from advertising_claude_execute import main
        else:from advertising_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='10-keplerian-tomato-traveling-salesperson':
        if len(sys.argv)>2 and sys.argv[2]=='claude':
            from kttsp_claude_execute import main
        else:from kttsp_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='09-torso-decompositions':
        if len(sys.argv)>2 and sys.argv[2]=='claude':
            from torso_claude_execute import main
        else:
            from torso_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='08-interferometric-mission':
        if len(sys.argv)>2 and sys.argv[2]=='claude':
            from interferometric_claude_execute import main
        else:
            from interferometric_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='07-programmable-cubes':
        from cubes_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='06-wormhole-transportation-network':
        from wormhole_execute import main
        return main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='05-morphing-rovers':
        from morphing_execute import main as rovers_main
        return rovers_main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='04-quantum-communications-constellations':
        from quantum_execute import main as qcc_main
        return qcc_main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=='03-mining':
        from mining_execute import main as mining_main
        return mining_main()
    if len(sys.argv)>1 and sys.argv[1]=='02-trappist-tour':
        from trappist_execute import main as trappist_main
        return trappist_main()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('challenge',choices=[CHALLENGE,'02-trappist-tour','03-mining','04-quantum-communications-constellations']);p.add_argument('model',choices=MODELS);p.add_argument('--problem',choices=['main'],default='main')
    p.add_argument('--quick',action='store_true',help='Reduced-budget smoke test: Claude original --quick; ChatGPT reduced original command options')
    p.add_argument('--procs',type=int,default=2,help='Claude worker count (two as in original reported environment)')
    p.add_argument('--compiler',default=os.environ.get('CXX','g++'));p.add_argument('--out',type=Path);p.add_argument('--prepare-only',action='store_true')
    a=p.parse_args()
    if a.procs<1:p.error('Positive worker count required')
    c=challenge_path(a.challenge,a.problem);through='prepare' if a.prepare_only else 'full'
    out=unique_run(a.challenge,execution_run_label(a.model,a.quick,through),a.out,problem=a.problem)
    t0=time.time();args=delivered_args(a.model,a.quick,a.procs)
    d=dict(schema_version=1,challenge=a.challenge,problem_id=a.problem,model=a.model,
        scope='original LLM-delivered fresh-data entry point',execution_kind='delivered_entrypoint',
        historical_winning_run_reconstruction='not_established',
        status='running',quick=a.quick,through=through,
        settings={'delivered_arguments':args,'entrypoint':'solve.py fresh' if a.model=='chatgpt' else 'run.py'},
        historical_search_inputs_used=False,original_solution_used_as_search_input=False,
        input_sha256={'evaluator':EVAL_SHA,'candidate_database':DATA_SHA},
        environment={'python':sys.version,'platform':platform.platform(),'packages':{}})
    for name in ('numpy','matplotlib','highspy','scipy'):
        try:d['environment']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:d['environment']['packages'][name]=None
    code=2
    try:
        work,d['staged_algorithm_sources']=clean_stage(c,a.model,out)
        env,d['compiler_adapter']=compiler_environment(out,a.compiler)
        d['preparation_seconds']=time.time()-t0
        if a.prepare_only:d['status']='prepared';code=0
        else:
            if importlib.util.find_spec('highspy') is None:raise ImportError('Install the original solver dependencies before execution (highspy is required).')
            if a.model=='claude' and importlib.util.find_spec('scipy') is None:raise ImportError('SciPy is required.')
            target=out/'solver';program='solve.py' if a.model=='chatgpt' else 'run.py'
            cmd=[sys.executable,str(work/program),*args,'--out',str(target)]
            d['command']=[Path(sys.executable).name,program,*args,'--out','<run>/solver']
            print('Executing delivered entry point:',program,*args,flush=True)
            print('Program log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:
                subprocess.run(cmd,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            artifact=target/('history.json' if a.model=='chatgpt' else 'best_solution.json')
            vector=load_json(artifact)
            if a.model=='claude':
                vector=vector[0]['decisionVector']
                if (target/'summary.json').is_file():
                    d['delivered_summary']=load_json(target/'summary.json')
            write_json(out/'solution.json',vector);d['solution_sha256']=sha256(out/'solution.json')
            r=audit_vector(c,vector);d['result']=r
            h=load_json(c/a.model/'metadata.json')['result']
            d['comparison']={'archived_official_fitness':h['official_fitness'],'archived_exact_min_material':h['exact_min_material'],'same_official_fitness':r['official_fitness']==h['official_fitness'],'same_physical_objective':Decimal(r['exact_min_material'])==Decimal(h['exact_min_material']),'official_fitness_difference':r['official_fitness']-h['official_fitness']}
            d['status']='completed_full' if r['feasible'] else 'infeasible_schedule';code=0 if r['feasible'] else 2
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}')
        print(f'Execution stopped: {e}',file=sys.stderr)
    finally:
        d['elapsed_wall_seconds']=time.time()-t0;receipt(out,d)
        print_run_report(out)
    return code

if __name__=='__main__':sys.exit(main())
