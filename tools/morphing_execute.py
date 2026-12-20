"""Execute the original Morphing Rovers search from fresh official data, without changing its algorithms."""
import argparse, importlib.metadata, os, platform, shutil, subprocess, sys,time,zipfile
from pathlib import Path
from common import MODELS,problem_path,load_json,write_json,sha256,check_sha,unique_run,execution_run_label
from morphing_rovers import CHALLENGE,audit_vector,comparison,input_hashes
SOURCE_EXT={'.py','.cpp','.c','.h','.hpp','.sh'}
def stage(c,m,out):
    work=out/'algorithm';work.mkdir();prefix=m+'/algorithm/';staged=[]
    manifest=load_json(c/'provenance-manifest.json')['files']
    for row in manifest:
        rel=row['repository_path']
        if not rel.startswith(prefix):continue
        src=c/rel;check_sha(src,row['sha256']);dest=work/rel[len(prefix):];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
        if src.suffix in SOURCE_EXT:staged.append(dict(path=dest.relative_to(work).as_posix(),sha256=row['sha256']))
    for rel,h in input_hashes(c).items():
        sub=rel[len('problem/'):];dest=work/(('official/morphing_udp_official.py' if m=='claude' else 'official.py') if sub=='official.py' else sub)
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,dest)
    if m=='claude':
        # The original preflight needs lowercase Map1.jpg (present) and official evaluator.
        # The delivered evaluator uses the exact case of the other files, already supplied.
        (work/'logs').mkdir()
    return work,staged

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('model',choices=MODELS);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--quick',action='store_true',help='Claude original QUICK=1 pipeline; ChatGPT has no documented quick option');p.add_argument('--prepare-only',action='store_true');p.add_argument('--preflight',action='store_true',help='Claude: run original build and map preparation only');p.add_argument('--threads',type=int,default=7);p.add_argument('--out',type=Path);a=p.parse_args(argv);m=a.model
    if a.threads<1:p.error('--threads must be positive')
    if a.quick and m=='chatgpt':p.error('ChatGPT has no delivered quick configuration')
    if a.preflight and (m!='claude' or a.prepare_only or a.quick):p.error('--preflight is Claude-only and separate from --prepare-only or --quick')
    c=problem_path(CHALLENGE,a.problem);through='prepare' if a.prepare_only else 'preflight' if a.preflight else 'full';out=unique_run(CHALLENGE,execution_run_label(m,a.quick,through),a.out,problem=a.problem);t=time.time()
    cmd=[sys.executable,'run.py','search','--threads',str(a.threads)] if m=='chatgpt' else ['bash','reproduce.sh']
    info=dict(schema_version=1,challenge=CHALLENGE,problem_id=a.problem,model=m,scope='Original delivered program with fresh official data',execution_kind='delivered_entrypoint',historical_winning_run_reconstruction='not_established',status='running',quick=a.quick,through=through,settings=dict(delivered_arguments=cmd[1:],quick_environment='1' if a.quick else None,threads=a.threads if m=='chatgpt' else None),historical_search_inputs_used=False,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform(),packages={}))
    for name in ('numpy','torch','torchvision','imageio','matplotlib','pillow'):
        try:info['environment']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:info['environment']['packages'][name]=None
    code=2
    try:
        work,info['staged_algorithm_sources']=stage(c,m,out);env=os.environ.copy()
        env.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLBACKEND='Agg');env.pop('QUICK',None)
        if a.quick:env['QUICK']='1'
        if a.prepare_only:info['status']='prepared';code=0
        else:
            if sys.platform!='linux' or platform.machine() not in ('x86_64','AMD64'):raise RuntimeError('Original compiled optimizers require Linux x86-64 with AVX2/OpenMP; use Linux or WSL 2.')
            if not shutil.which('g++'):raise FileNotFoundError('g++ compiler missing')
            info['environment']['compiler']=subprocess.check_output(['g++','--version'],text=True).splitlines()[0]
            print('Program log:',out/'program.log',flush=True)
            with (out/'program.log').open('w') as log:
                def run(cmd):
                    log.write('>> '+' '.join(cmd)+'\n');log.flush()
                    subprocess.run(cmd,cwd=work,env=env,stdout=log,stderr=log,check=True)
                if a.preflight:
                    run(['bash','get_data.sh']);run(['bash','src/build.sh']);run([sys.executable,'prep_maps.py'])
                    if not (work/'src/librover.so').is_file() or not (work/'src/libplanner.so').is_file() or not (work/'data/maps.bin').is_file():raise RuntimeError('Missing preflight output')
                    info['status']='preflight_passed';code=0
                else:run(cmd)
            if not a.preflight:
                if m=='chatgpt':
                    generated=list(work.glob('optimization-*/new_best.json'))
                    if len(generated)!=1:raise RuntimeError('Expected exactly one new_best.json')
                    shutil.copy2(generated[0],out/'solution.json')
                else:
                    import numpy as np
                    with np.load(work/'data/FINAL.npz') as d:
                        x=np.r_[d['x'].astype(float),d['arch'].astype(float)].tolist()
                    write_json(out/'solution.json',x)
                v=load_json(out/'solution.json');info['solution_sha256']=sha256(out/'solution.json');info['result']=audit_vector(c,v)
                info['comparison']=comparison(info['result'],load_json(c/m/'metadata.json'),v,load_json(c/m/'solution.json'))
                info['status']='completed_full' if info['result']['feasible'] and info['result']['aggregation_matches'] else 'invalid_result';code=0 if info['status']=='completed_full' else 2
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
