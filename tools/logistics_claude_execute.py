"""Stage and execute Claude's delivered Logistics programs without algorithm changes."""
import argparse,csv,gzip,os,platform,shutil,signal,subprocess,sys,time,zipfile
from pathlib import Path
from common import ROOT,problem_path,load_json,write_json,sha256,check_sha,unique_run,print_run_report
from logistics import CID,IDS,input_hashes,audit_vector,summary,comparison

def stage(c,out,conditional=False):
    work=out/'source';work.mkdir();sources=[];historical={}
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('claude/algorithm/'):
            dest=rel.removeprefix('claude/algorithm/');sources.append(dict(path=dest,sha256=row['sha256']))
        elif rel.startswith('official/') and Path(rel).suffix in ('.py','.txt') and Path(rel).name not in ('sha256.txt','__init__.py','submission_helper.py'):
            name=Path(rel).name
            dest='official_evaluators/'+(name.removesuffix('.py')+'_udp.py' if name.endswith('.py') else 'data/spoc4/ltl/'+name)
        else:continue
        check_sha(c/rel,row['sha256']);p=work/dest;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/rel,p)
    if conditional:
        row=next(r for r in load_json(ROOT/'challenges'/CID/'original-archive-manifest-claude.json')['files'] if r['archive_member'].endswith('/transfer_archive.sols.gz'))
        src=ROOT/row['repository_path'];check_sha(src,row['sha256'])
        dest=work/'trajectory/archive/transfer_archive.sols';dest.parent.mkdir(parents=True,exist_ok=True)
        with gzip.open(src,'rb') as f,dest.open('wb') as g:shutil.copyfileobj(f,g)
        historical={'compressed_archive_sha256':row['sha256'],'decompressed_archive_sha256':sha256(dest)}
    return work,sources,historical

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CID]);p.add_argument('model',choices=['claude']);p.add_argument('--problem',choices=IDS,required=True);p.add_argument('--conditional',action='store_true');p.add_argument('--prepare-only',action='store_true');p.add_argument('--quick',action='store_true');p.add_argument('--time-limit',type=float);p.add_argument('--out',type=Path);a=p.parse_args(argv)
    pid=a.problem;conditional=a.conditional
    if conditional and pid!='trajectory-matching':p.error('Only Trajectory Matching has a delivered archive replay.')
    if conditional and a.quick:p.error('Choose conditional or quick, not both.')
    if a.time_limit is not None and a.time_limit<=0:p.error('Positive time limit required.')
    c=problem_path(CID,pid);out=unique_run(CID,'claude-'+('conditional' if conditional else 'quick' if a.quick else 'full')+('-prepare' if a.prepare_only else ''),a.out,pid)
    mode='conditional_archive_recipe' if conditional else 'delivered_fresh_program'
    start=time.monotonic();d=dict(schema_version=1,challenge=CID,problem_id=pid,model='claude',status='running',quick=a.quick,through='prepare' if a.prepare_only else 'full',execution_kind=mode,historical_winning_run_reconstruction='not_established',historical_search_inputs_used=conditional,original_solution_used_as_search_input=False,input_sha256=input_hashes(c),environment=dict(python=sys.version,platform=platform.platform()),stages=[],time_limit_seconds=a.time_limit)
    rc=1
    try:
        work,d['staged_algorithm_sources'],d['historical_input_sha256']=stage(c,out,conditional)
        if a.prepare_only:d['status']='prepared';rc=0
        else:
            if platform.system()!='Linux' or platform.machine() not in ('x86_64','AMD64') or 'avx512f' not in Path('/proc/cpuinfo').read_text().lower():
                raise RuntimeError('Original C++ requires Linux x86-64, GNU libmvec and hardware AVX-512. Use a compatible remote host; emulation is not a substitute.')
            d['environment']['compiler']=subprocess.check_output(['g++','--version'],text=True).splitlines()[0]
            dest=out/'solver'
            if pid.startswith('matching'):
                args=[sys.executable,'matching/solve_matching.py','--problem','i' if pid=='matching-i' else 'ii','--seconds',str((220 if pid=='matching-i' else 100) if a.quick else 1800),'--out',str(dest)]
            else:
                args=[sys.executable,'trajectory/solve_trajectory.py','--out',str(dest),'--procs','2']
                if conditional:args+=['--skip-search','--archive',str(work/'trajectory/archive/transfer_archive.sols'),'--passes','1']
                elif a.quick:args+=['--search-seconds','30','--per-bin','3','--passes','1','--seeds-per-pair','2']
                else:args+=['--search-seconds','900','--passes','3']
            d['command']=args
            print('Executing original program; log:',out/'program.log',flush=True)
            t=time.monotonic()
            with (out/'program.log').open('w') as log:
                proc=subprocess.Popen(args,cwd=work,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                try:code=proc.wait(timeout=a.time_limit)
                except (subprocess.TimeoutExpired,KeyboardInterrupt):
                    # Stop native subprocesses as well as the Python coordinator.
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    proc.wait()
                    d['stages'].append(dict(stage='original_delivered_program',elapsed_seconds=time.monotonic()-t,returncode=None,interrupted=True))
                    raise
            d['stages'].append(dict(stage='original_delivered_program',elapsed_seconds=time.monotonic()-t,returncode=code))
            if code:raise subprocess.CalledProcessError(code,args)
            x=load_json(dest/f'submission_{pid}.json')[0]['decisionVector'];r=summary(audit_vector(c,pid,x))
            write_json(out/'solution.json',x);d['solution_sha256']=sha256(out/'solution.json')
            d['result']=r;d['comparison']=comparison(c,pid,r,x,'claude')
            rc=0 if r['feasible'] and r['arithmetic_agrees'] else 1
            d['status']=('completed_conditional' if conditional else 'completed_full') if rc==0 else 'completed_no_feasible_solution'
    except (Exception,KeyboardInterrupt) as e:
        d.update(status='time_limit_reached' if isinstance(e,subprocess.TimeoutExpired) else 'failed_or_interrupted',error=f'{type(e).__name__}: {e}');print(d['error'],file=sys.stderr)
        if (out/'program.log').is_file():
            with (out/'program.log').open('rb') as f:f.seek(max(0,(out/'program.log').stat().st_size-16384));(out/'diagnostics.txt').write_bytes(f.read())
    finally:
        d['elapsed_wall_seconds']=time.monotonic()-start;write_json(out/'run.json',d)
        with zipfile.ZipFile(out/'run-report.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('run.json','solution.json','diagnostics.txt'):
                if (out/name).is_file():z.write(out/name,name)
        print_run_report(out)
    return rc
