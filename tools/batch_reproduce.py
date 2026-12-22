#!/usr/bin/env python3
"""Batch archived verification and original delivered-program execution with Conda.

Only compact receipts are exported. Source code and historical experiment outputs
are never modified. The controller needs only standard-library Python 3.10+.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import time
import zipfile

from common import ROOT, MODELS, sha256, load_json
from batch_environments import recipes, INTERFEROMETRIC, LOGISTICS, KTTSP_INSTALLER

LINUX_X86 = platform.system() == 'Linux' and platform.machine() in ('x86_64','AMD64')
QUICK = {('01','chatgpt'),('01','claude'),('02','chatgpt'),('02','claude'),
         ('03','chatgpt'),('03','claude'),('04','claude'),('05','claude'),
         ('07','claude'),('08','claude'),('09','claude'),('11','claude'),('12','claude')}

def now():
    return datetime.now(timezone.utc).isoformat()

def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    tmp.replace(path)

def jobs(challenges=None, models=None, problems=None):
    """Include explicit pending entries rather than treating missing solutions as failures."""
    ret=[]
    for f in sorted((ROOT/'challenges').glob('*/challenge.json')):
        c=load_json(f);cid=c['challenge_id']
        if challenges and cid not in challenges and cid[:2] not in [x.zfill(2) for x in challenges]:continue
        for p in c['problems']:
            pid=p['problem_id']
            if problems and pid not in problems:continue
            for m in MODELS:
                if models and m not in models:continue
                folder=f.parent/'problems'/pid/m
                available=m in p.get('models_available',MODELS) and (folder/'metadata.json').is_file()
                ret.append(dict(challenge=cid,problem_id=pid,model=m,available=available,
                                key=f'{cid}/{pid}/{m}',
                                quick_supported=(cid[:2],m) in QUICK and not (cid[:2]=='09' and pid=='small')))
    return ret

def recipe_for(j, phase):
    return recipes(j['challenge'],j['problem_id'],j['model'],phase,LINUX_X86)

def recipe_fingerprint(r):
    # Include the dependency files and the original pinned installers in the cache key.
    files=set(r.requirements)
    if r.yaml:files.add(r.yaml)
    if r.special=='interferometric':
        files.update(str(INTERFEROMETRIC/name) for name in ('install.sh','requirements.txt','conda-sha256.txt'))
    if r.special=='logistics':files.add(str(LOGISTICS/'pk2.py'))
    if r.special=='kttsp':files.add(str(KTTSP_INSTALLER))
    spec=dict(recipe=asdict(r),dependency_sha256={f:sha256(ROOT/f) for f in sorted(files)},
              platform=platform.system(),machine=platform.machine())
    key=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:14]
    return spec,key

def identity(j):
    return [j['challenge'],j['model'],'--problem',j['problem_id']]

def archived_command(j):
    return ['tools/verify.py',j['challenge'],'--model',j['model'],'--problem',j['problem_id']]

def optimize_command(j, mode, out):
    cmd=['tools/optimize.py',*identity(j),'--out',str(out)]
    if mode=='quick':cmd.append('--quick')
    if j['challenge'].startswith('05-') and j['model']=='chatgpt':cmd+=['--threads','7']
    return cmd

def parse_dictionary(stdout, j):
    """Get the explicit final JSON object, allowing evaluator diagnostic text before it."""
    decoder=json.JSONDecoder()
    # Prefer the whole output; otherwise consider only complete final objects.
    candidates=[stdout.strip()]+[stdout[i:].strip() for i,c in enumerate(stdout) if c=='{' and (i==0 or stdout[i-1]=='\n')]
    for candidate in candidates:
        try:
            value,end=decoder.raw_decode(candidate)
            if candidate[end:].strip():continue
        except ValueError:continue
        if isinstance(value,dict) and all(value.get(k)==j[k] for k in ('challenge','problem_id','model')):
            return value
    return None

def stop_process(proc):
    """Interrupt the Unix subprocess group; wrappers handle their own separately launched groups."""
    try:os.killpg(proc.pid,signal.SIGINT)
    except ProcessLookupError:return
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:pass
    # The leader can exit before a worker; signal the group again regardless.
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:return
    try:proc.wait(timeout=5)
    except subprocess.TimeoutExpired:pass
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.wait()

class Batch:
    def __init__(self, path, conda, state):
        self.path=path
        self.conda=conda
        self.state=state
        self.cache=ROOT/'runs/batch-environments'
        self.runtime={}
        self.env=os.environ.copy()
        # Prevent an unrelated active environment or minimal PyKEP installation
        # from leaking into the deliberately isolated environment.
        for key in ('PYTHONPATH','PYTHONHOME','LD_LIBRARY_PATH','DYLD_LIBRARY_PATH'):
            self.env.pop(key,None)
        self.env.update(PYTHONNOUSERSITE='1',MPLBACKEND='Agg',PYTHONUNBUFFERED='1')
        self.save()

    def save(self):
        atomic_json(self.path/'batch.json',self.state)

    def call(self, cmd, log, *, extra=None, timeout=None):
        log.parent.mkdir(parents=True,exist_ok=True)
        stdout=log.with_suffix('.stdout.txt');stderr=log.with_suffix('.stderr.txt')
        started=now();t=time.monotonic()
        print(f'  Logs: {stdout.relative_to(self.path)} and {stderr.relative_to(self.path)}',flush=True)
        timed_out=False
        with stdout.open('w',encoding='utf-8') as out,stderr.open('w',encoding='utf-8') as err:
            proc=subprocess.Popen([str(x) for x in cmd],cwd=ROOT,env={**self.env,**(extra or {})},
                                  stdout=out,stderr=err,start_new_session=True)
            try:
                while True:
                    remain=None if timeout is None else timeout-(time.monotonic()-t)
                    if remain is not None and remain<=0:
                        timed_out=True;stop_process(proc);break
                    try:proc.wait(timeout=60 if remain is None else min(60,remain));break
                    except subprocess.TimeoutExpired:
                        print(f'    still running ({(time.monotonic()-t)/60:.1f} min)',flush=True)
            except KeyboardInterrupt:
                stop_process(proc)
                raise
        result=dict(command=[str(x) for x in cmd],started_utc=started,elapsed_seconds=time.monotonic()-t,
                    returncode=proc.returncode,timed_out=timed_out,
                    stdout=str(stdout.relative_to(self.path)),stderr=str(stderr.relative_to(self.path)))
        return result

    def conda_command(self, prefix, args, special=''):
        base=[self.conda,'run','--no-capture-output','-p',str(prefix)]
        if special=='interferometric':
            # Match the documented activated venv, including PATH for child programs.
            return [*base,'bash','-c','source "$1"; shift; exec python "$@"','batch',str(prefix/'interferometric-venv/bin/activate'),*args]
        return [*base,'python',*args]

    def extra_env(self, r, prefix):
        if r.special=='interferometric':
            # Use the byte-identical libraries unpacked by the original installer
            # first, followed by its isolated Conda runtime (including oneTBB).
            return {'LD_LIBRARY_PATH':os.pathsep.join(map(str,(prefix/'interferometric-venv/lib',prefix/'lib')))}
        if r.special=='logistics':
            pk=prefix/'logistics-pk/.pk2/lib'
            return {'PYTHONPATH':str(pk/'python3.12/site-packages'),'LD_LIBRARY_PATH':str(pk)}
        if r.special=='kttsp':
            return {'PYTHONPATH':str(prefix/'kttsp-pk/pk/lib/python3.12/site-packages')}
        return {}

    def environment(self,r):
        spec,key=recipe_fingerprint(r)
        if key in self.runtime:return self.runtime[key]
        item=self.state['environments'].setdefault(key,dict(**spec,status='pending',steps=[]))
        self.runtime[key]=None
        if r.linux_only and not LINUX_X86:
            item.update(status='unsupported_platform',error='This recipe uses Linux x86-64 packages or an explicitly Linux-only installer.')
            self.save();return None
        self.cache.mkdir(parents=True,exist_ok=True)
        marker=self.cache/f'{r.name}-{key}.json'
        prefix=None
        if marker.is_file():
            old=load_json(marker)
            candidate=Path(old['prefix'])
            if candidate.resolve().is_relative_to(self.cache.resolve()) and candidate.is_dir() and (candidate/'conda-meta/history').is_file():
                prefix=candidate
        try:
            if prefix is None:
                prefix=self.cache/f'{r.name}-{key}-{time.time_ns()}'
                if r.yaml:
                    cmd=[self.conda,'env','create','--prefix',str(prefix),'--file',str(ROOT/r.yaml)]
                    # CONDA_ALWAYS_YES controls prompts across Conda versions.
                else:
                    extras=['curl','unzip','zstd'] if r.special=='interferometric' else []
                    cmd=[self.conda,'create','--yes','--prefix',str(prefix),'-c','conda-forge','--override-channels',f'python={r.python}','pip',*extras,*r.conda_packages]
                steps=[('create',cmd,{})]
                if r.requirements or r.packages:
                    req=[x for f in r.requirements for x in ('-r',str(ROOT/f))]
                    steps.append(('pip',self.conda_command(prefix,['-m','pip','install',*req,*r.packages]),{}))
                if r.special=='interferometric':
                    steps.append(('original-installer',[self.conda,'run','--no-capture-output','-p',str(prefix),'bash',
                                                       str(ROOT/INTERFEROMETRIC/'install.sh'),str(prefix/'interferometric-venv')],
                                  {'PYTHON':str(prefix/'bin/python'),**self.extra_env(r,prefix)}))
                for label,cmd,extra in steps:
                    ev=self.call(cmd,self.path/'environments'/key/f'{len(item["steps"]):02d}-{label}.log',
                                 extra={'CONDA_ALWAYS_YES':'true',**extra})
                    item['steps'].append(ev);self.save()
                    if ev['returncode']!=0:raise RuntimeError(f'{label} failed; see installation logs')
                if r.special in ('logistics','kttsp'):
                    # The original installers write alongside their own files.
                    # Run byte-identical copies inside the environment.
                    installer=ROOT/(LOGISTICS/'pk2.py' if r.special=='logistics' else KTTSP_INSTALLER)
                    dest=prefix/(r.special+'-pk');dest.mkdir()
                    shutil.copy2(installer,dest/installer.name)
                    ev=self.call(self.conda_command(prefix,[str(dest/installer.name)]),
                                 self.path/'environments'/key/'pykep-installer.log')
                    item['steps'].append(ev);self.save()
                    if ev['returncode']!=0:raise RuntimeError('Original PyKEP installer failed')
            item['prefix']=str(prefix)
            # Snapshot actual package versions, not just requested pins.
            snapshot='import sys,platform,json,importlib.metadata as m; native={}; '
            if r.special in ('logistics','kttsp'):
                snapshot+='import pykep; assert pykep.version=="2.6.4"; native["pykep"]=pykep.version; '
            if r.special=='interferometric':
                snapshot+='import heyoka; assert heyoka.__version__=="3.2.0"; native["heyoka"]=heyoka.__version__; '
            if r.name=='trappist-verify':
                snapshot+='import pykep,pygmo; assert pykep.version=="2.6.4" and pygmo.__version__=="2.19.7"; native.update(pykep=pykep.version,pygmo=pygmo.__version__); '
            if r.name=='kttsp-verify-native':
                snapshot+='import pykep; assert pykep.version=="2.6.4"; native["pykep"]=pykep.version; '
            if r.name=='qcc-verify-native':
                snapshot+='import pykep,pygmo; assert pykep.version=="2.6.4" and pygmo.__version__=="2.19.7"; native.update(pykep=pykep.version,pygmo=pygmo.__version__); '
            if r.name=='torso-verify-native':
                snapshot+='import pygmo,torch; assert pygmo.__version__=="2.19.7" and torch.__version__=="2.6.0"; native.update(pygmo=pygmo.__version__,torch=str(torch.__version__)); '
            if r.name=='advertising-verify-native':
                snapshot+='import heyoka; assert heyoka.__version__=="7.15.0"; native["heyoka"]=heyoka.__version__; '
            snapshot+='print(json.dumps(dict(python=sys.version,platform=platform.platform(),native_versions=native,packages=sorted([(d.metadata.get("Name") or "unknown",d.version) for d in m.distributions()]))))'
            ev=self.call(self.conda_command(prefix,['-c',snapshot],r.special),
                         self.path/'environments'/key/'versions.log',extra=self.extra_env(r,prefix))
            item['steps'].append(ev)
            if ev['returncode']!=0:raise RuntimeError('Environment Python could not start')
            item['actual_environment']=json.loads((self.path/ev['stdout']).read_text())
            item['status']='ready';item.pop('error',None)
            atomic_json(marker,dict(prefix=str(prefix),recipe_sha256=key))
            self.runtime[key]=(prefix,r)
            self.save()
            return self.runtime[key]
        except (OSError,ValueError,RuntimeError) as e:
            item.update(status='setup_failed',error=str(e));self.save()
            return None

    def step(self,j,phase,mode,timeout=None):
        folder=self.path/'cases'/j['key']
        entry=j.setdefault('steps',{}).setdefault(phase,{})
        if entry.get('status') in ('passed','failed','skipped','setup_failed','unsupported_platform','timed_out','no_report','no_dictionary'):
            return
        if not j['available']:
            entry.update(status='skipped',reason='Original model results not available');self.save();return
        if phase=='execute' and mode=='quick' and not j['quick_supported']:
            entry.update(status='skipped',reason='No documented quick mode');self.save();return
        r=recipe_for(j,'verify' if phase=='archived' else 'execute')
        # Run-report verification uses the evaluator environment, except where
        # that verifier imports model-specific libraries (handled by documented recipes).
        if phase=='new_verification':
            receipt=folder/'run-report.zip'
            if not receipt.is_file():
                entry.update(status='skipped',reason='No compact run report available');self.save();return
            r=recipe_for(j,'verify')
        env_key=recipe_fingerprint(r)[1];entry['environment']=env_key
        environment=self.environment(r)
        if environment is None:
            e=self.state['environments'][env_key]
            entry.update(status=e['status'],reason=e.get('error'));self.save();return
        prefix,r=environment
        extra=self.extra_env(r,prefix)
        if j['challenge'].startswith('06-'):
            if not self.state.get('wormhole_data_ready'):
                prep=self.call(self.conda_command(prefix,['tools/prepare_wormhole_data.py'],r.special),
                               self.path/'environments'/env_key/'wormhole-data.log',extra=extra)
                self.state['wormhole_preparation']=prep
                self.state['wormhole_data_ready']=prep['returncode']==0;self.save()
                if not self.state['wormhole_data_ready']:
                    entry.update(status='setup_failed',reason='Official Wormhole data preparation failed');self.save();return
        if phase=='archived':args=archived_command(j)
        elif phase=='execute':
            # Each attempt has a new directory; never overwrite existing runs.
            run=ROOT/'runs'/j['challenge']/j['problem_id']/(j['model']+'-'+mode)/('batch-'+str(time.time_ns()))
            entry['run_directory']=str(run.relative_to(ROOT))
            print('  New run directory:',run,flush=True)
            args=optimize_command(j,mode,run)
        else:args=['tools/verify_run.py',str(receipt)]
        entry.update(status='running',started_utc=now());self.save()
        print(f'{phase}: {j["key"]}',flush=True)
        try:
            ev=self.call(self.conda_command(prefix,args,r.special),folder/(phase+'.log'),
                         extra=extra,timeout=timeout if phase=='execute' else None)
            entry.update(ev)
            entry['status']='timed_out' if ev['timed_out'] else 'passed' if ev['returncode']==0 else 'failed'
            if phase=='execute':
                source=run/'run-report.zip'
                if source.is_file():
                    folder.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(source,folder/'run-report.zip')
                    entry['receipt_sha256']=sha256(source)
                    with zipfile.ZipFile(source) as z:
                        information=json.loads(z.read('run.json'))
                    entry['optimizer_status']=information.get('status')
                    entry['receipt']=str((folder/'run-report.zip').relative_to(self.path))
                elif entry['status']=='passed':entry['status']='no_report'
            else:
                value=parse_dictionary((self.path/ev['stdout']).read_text(errors='replace'),j)
                if value is not None:
                    dest=folder/(phase+'.json');atomic_json(dest,value);entry['dictionary']=str(dest.relative_to(self.path))
                elif entry['status']=='passed':entry['status']='no_dictionary'
        except KeyboardInterrupt:
            entry['status']='interrupted'
            if phase=='execute' and (run/'run-report.zip').is_file():
                dest=folder/'interrupted-run-report.zip'
                shutil.copy2(run/'run-report.zip',dest)
                entry['interrupted_receipt']=str(dest.relative_to(self.path))
            self.save();raise
        except (OSError,ValueError,zipfile.BadZipFile,KeyError) as e:
            entry.update(status='failed',error=f'{type(e).__name__}: {e}')
        finally:self.save()

    def archive(self):
        """Keep all JSON dictionaries, exact original run-report ZIPs, bounded log tails."""
        dest=self.path/'batch-report.zip';tmp=dest.with_suffix('.tmp')
        self.state['last_export_utc']=now();self.save()
        from batch_summary import write_summary
        summary=write_summary(self.state,self.path)
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            z.write(self.path/'batch.json','batch.json')
            z.write(summary,'summary.csv')
            for p in sorted(self.path.rglob('*')):
                if not p.is_file():continue
                rel=p.relative_to(self.path)
                if rel.parts[0] not in ('cases','environments'):continue
                if p.name.endswith('run-report.zip') or p.suffix=='.json':
                    z.write(p,rel.as_posix())
                elif p.name.endswith(('.stdout.txt','.stderr.txt')):
                    # All logs stay on disk; include bounded diagnostic tails.
                    with p.open('rb') as f:
                        f.seek(max(0,p.stat().st_size-16384));tail=f.read()
                    z.writestr(rel.as_posix()+'.tail',tail)
        tmp.replace(dest)
        return dest

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('verify','quick','full'),default='verify',
                   help='verify archived solutions only; quick = documented smoke tests; full = original delivered fresh executions')
    p.add_argument('--challenge',nargs='+',help='Challenge numbers (01 ... 12) or complete IDs')
    p.add_argument('--model',nargs='+',choices=MODELS)
    p.add_argument('--problem',nargs='+',help='Problem IDs, e.g. small medium or matching-i')
    p.add_argument('--timeout-hours',type=float,help='Optional external wall-clock limit per optimization (reported as interrupted/timeout, not complete)')
    p.add_argument('--plan',action='store_true',help='List selected jobs and environments without installing or running anything')
    p.add_argument('--resume',type=Path,help='Resume the earlier batch directory; retains finished outcomes')
    a=p.parse_args(argv)
    if a.timeout_hours is not None and (not math.isfinite(a.timeout_hours) or a.timeout_hours<=0):p.error('Positive finite timeout required')
    if a.resume and (a.challenge or a.model or a.problem or a.plan or a.mode!='verify' or a.timeout_hours is not None):
        p.error('Resume uses the original selection, mode and timeout; supply only --resume')
    if a.resume:
        path=a.resume.expanduser().resolve()
        state=load_json(path/'batch.json')
        expected=state.get('repository_tool_sha256',{})
        if any(not (ROOT/'tools'/k).is_file() or sha256(ROOT/'tools'/k)!=v for k,v in expected.items()):
            p.error('Repository tools have changed since this batch began. Use the original repository version to resume, or start a new batch.')
        mode=state['mode'];timeout=state['timeout_seconds']
        selected=state['jobs']
    else:
        selected=jobs(a.challenge,a.model,a.problem)
        if not selected:p.error('No matching jobs')
        mode=a.mode;timeout=None if a.timeout_hours is None else a.timeout_hours*3600
    if a.plan:
        for j in selected:
            if not j['available']: print(j['key'],': pending original results');continue
            v=recipe_for(j,'verify');e=recipe_for(j,'execute')
            def name(r):return r.name+(' (requires Linux x86-64)' if r.linux_only and not LINUX_X86 else '')
            print(j['key'],': verify',name(v),'; execute',name(e) if mode=='full' or mode=='quick' and j['quick_supported'] else 'not selected')
        return 0
    if os.name!='posix':p.error('Run in macOS/Linux terminal, or Windows WSL 2; not native Windows.')
    conda=os.environ.get('CONDA_EXE') or shutil.which('conda')
    if not conda:p.error('Conda is required. Install Miniconda/Miniforge and open a Conda-enabled terminal.')
    if not a.resume:
        path=ROOT/'runs/batches'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        if path.exists():path=path.with_name(path.name+'-'+str(time.time_ns()))
        path.mkdir(parents=True)
        state=dict(schema_version=1,created_utc=now(),mode=mode,timeout_seconds=timeout,
                   repository_tool_sha256={p.name:sha256(p) for p in sorted((ROOT/'tools').glob('*.py'))},
                   platform=platform.platform(),machine=platform.machine(),controller_python=sys.version,
                   jobs=selected,environments={},status='running')
    if not a.resume and os.environ.get('SPOC_AI_CONTAINER_IMAGE'):
        state['execution_context']={
            'kind':'linux_x86_64_docker',
            'image_id':os.environ['SPOC_AI_CONTAINER_IMAGE'],
            'host_platform':os.environ.get('SPOC_AI_CONTAINER_HOST','unknown'),
            'note':'Container CPU architecture may be emulated; wall-clock times are environment specific.'}
    state['status']='running'
    batch=Batch(path,conda,state)
    print('Batch directory:',path,flush=True)
    try:
        # Evaluate every archived solution first, then execute and verify new runs.
        for j in selected:
            batch.step(j,'archived',mode)
        if mode!='verify':
            for j in selected:
                batch.step(j,'execute',mode,timeout)
                batch.step(j,'new_verification',mode)
        state['status']='finished'
    except KeyboardInterrupt:
        state['status']='interrupted'
    finally:
        report=batch.archive()
        print('Upload this compact archive:',report,flush=True)
    counts={}
    for j in selected:
        for e in j.get('steps',{}).values():counts[e['status']]=counts.get(e['status'],0)+1
    print(json.dumps(counts,indent=2))
    print(report)
    return 130 if state['status']=='interrupted' else 1 if any(counts.get(k) for k in ('failed','setup_failed','unsupported_platform','timed_out','no_report','no_dictionary')) else 0

if __name__=='__main__':sys.exit(main())
