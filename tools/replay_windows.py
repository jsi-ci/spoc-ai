#!/usr/bin/env python3
"""Replay ChatGPT's original three-material window search from its saved starting pool."""
import argparse,subprocess,sys,time,json
from pathlib import Path
from common import CHALLENGE,challenge_path,load_json,check_sha,sha256,unique_run,write_json
from delivered_execution import clean_stage,compiler_environment

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge',choices=[CHALLENGE]);p.add_argument('--out',type=Path);p.add_argument('--compiler',default='g++')
    a=p.parse_args();c=challenge_path(a.challenge);o=unique_run(a.challenge,'chatgpt-window-replay',a.out);t=time.monotonic()
    work,_=clean_stage(c,'chatgpt',o)
    rel='chatgpt/algorithm/dual/start_three.txt';manifest=load_json(c/'provenance-manifest.json')
    expected=next(r['sha256'] for r in manifest['files'] if r['repository_path']==rel)
    check_sha(c/rel,expected)
    import shutil
    shutil.copy2(c/rel,work/'dual/start_three.txt')
    env,compiler=compiler_environment(o,a.compiler);env['TMPDIR']=str(o/'temp');Path(env['TMPDIR']).mkdir()
    stream=o/'window-stream.txt';log=o/'window-replay.log'
    with log.open('w') as f:subprocess.run([sys.executable,'dual/three.py','--output',str(stream)],cwd=work,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
    reference=c/'chatgpt/algorithm/experiments/three_windows.txt'
    original=reference.read_bytes();new=stream.read_bytes()
    report={'challenge':a.challenge,'problem_id':'main','model':'chatgpt','scope':'conditional original window-generator replay','archived_starting_pool_used':True,'starting_pool_sha256':expected,'seed':712397,'rounds':320,'compiler_adapter':compiler,'historical_stream_sha256':sha256(reference),'new_stream_sha256':sha256(stream),'byte_identical':new==original,'original_rows':len(original.splitlines()),'new_rows':len(new.splitlines()),'matching_rows':sum(x==y for x,y in zip(original.splitlines(),new.splitlines())),'last_window_matches':new.splitlines()[-1].split()[:23]==original.splitlines()[-1].split()[:23],'elapsed_wall_seconds':time.monotonic()-t}
    write_json(o/'window-replay.json',report);print(json.dumps(report,indent=2));return 0
if __name__=='__main__':sys.exit(main())
