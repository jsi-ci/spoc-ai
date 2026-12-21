"""Execute Claude's delivered C planner with original documented stages and no archived paths."""
import argparse,csv,os,platform,shutil,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
from common import problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from programmable_cubes import CID,NAMES,audit_vector,comparison,input_hashes,compact

SETTINGS={'iss':(6000,2400,102,.85,80,.5,1),'jwst':(30000,3000,302,.5,400,.5,0),'enterprise':(100000,900,201,.5,600,0,0)}

def stage(c,out):
    work=out/'source';work.mkdir();sources=[]
    prefix='claude/algorithm/'
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        src=c/rel;check_sha(src,row['sha256']);q=work/rel[len(prefix):];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,q)
        if q.suffix in {'.py','.cpp','.c','.hpp','.h'}:sources.append(dict(path=rel[len(prefix):],sha256=row['sha256']))
    # Same binary-to-text conversion as original export_data.py, limited to selected instance.
    input_hashes(c);name=NAMES[c.name];src=c/'official/data/spoc3/cubes/data'/name
    data=work/'data';data.mkdir();problem=data/(name+'.txt')
    I,IT,T,TT=[np.load(src/f,allow_pickle=False) for f in ('Initial_Config.npy','Initial_Cube_Types.npy','Target_Config.npy','Target_Cube_Types.npy')]
    with problem.open('w') as f:
        f.write(f'{len(I)}\n')
        for x,t in zip(I,IT):f.write(f'{x[0]} {x[1]} {x[2]} {t}\n')
        for x,t in zip(T,TT):f.write(f'{x[0]} {x[1]} {x[2]} {t}\n')
    return work,sources,problem

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['claude']);p.add_argument('--problem',choices=NAMES,required=True)
    mode=p.add_mutually_exclusive_group();mode.add_argument('--prepare-only',action='store_true');mode.add_argument('--quick',action='store_true',help='Use 5 s planner budget for a smoke run; a single candidate or postprocessing can exceed this.')
    p.add_argument('--out',type=Path);a=p.parse_args(argv)
    if os.name=='nt':p.error('Use Linux or Windows WSL 2 for the original C build.')
    c=problem_path(CID,a.problem);limit,budget,seed,lns,recov,bias,no_force=SETTINGS[a.problem]
    if a.quick:budget=5
    label='claude-'+('prepare' if a.prepare_only else 'quick' if a.quick else 'full')
    out=unique_run(CID,label,a.out,problem=a.problem);start=time.monotonic();rc=1
    d=dict(schema_version=1,challenge=CID,problem_id=a.problem,model='claude',status='running',quick=a.quick,through='prepare' if a.prepare_only else 'full',execution_kind='delivered_solver_stages',historical_winning_run_reconstruction='not_established',historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),numpy=np.__version__),settings=dict(entrypoint='opt3.c',time_seconds=budget,seed=seed,p_lns=lns,recov_cap=recov,cut_bias=bias,no_force=no_force))
    try:
        work,d['staged_algorithm_sources'],problem=stage(c,out);src=work/'src'
        cc=os.environ.get('CC','gcc');d['environment']['compiler']=subprocess.check_output([cc,'--version'],text=True).splitlines()[0]
        with (out/'program.log').open('w') as log:
            for name in ('sim','opt3','postopt','endgame'):
                subprocess.run([cc,'-O3','-march=native','-o',str(src/name),str(src/(name+'.c')),'-lm'],cwd=src,stdout=log,stderr=subprocess.STDOUT,check=True)
            if a.prepare_only:d['status']='prepared';rc=0
            else:
                print('Executing original planner; log:',out/'program.log',flush=True)
                def run(cmd):
                    d.setdefault('commands',[]).append(list(map(str,cmd)))
                    subprocess.run(list(map(str,cmd)),cwd=work,stdout=log,stderr=subprocess.STDOUT,check=True)
                best=out/'best.txt';raw=out/'evaluations.csv';post=out/'post.txt'
                run([src/'opt3',problem,limit,budget,seed,raw,best,time.time(),lns,'none',recov,bias,no_force])
                # Historical finalization uses these original routines, omitted from parts of run_all.sh.
                run([src/'postopt',problem,best,post,limit]);final=post
                if a.problem=='enterprise':
                    extended=out/'continued.txt';final=out/'final.txt'
                    run([src/'endgame',problem,post,limit,1,400,extended])
                    run([src/'postopt',problem,extended,final,limit])
                x=[int(v) for v in final.read_text().split()];write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
                r=audit_vector(c,x);d['result']=r;d['comparison']=comparison(c,r,'claude');d['same_command_sequence']=compact(x)==compact(load_json(c/'claude/solution.json'))
                d['logged_evaluations']=sum(1 for _ in raw.open())
                d['status']='completed_quick' if a.quick else 'completed_full';rc=0 if r['feasible'] and r['aggregation_matches'] else 1
                if rc:d['status']='verification_failed'
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','evaluations.csv'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
