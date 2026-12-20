"""Reconstruct the archived ChatGPT controller using its original compact final policy (not a search)."""
import argparse, shutil, subprocess, sys
from pathlib import Path
from common import problem_path,load_json,check_sha,unique_run
from morphing_rovers import CHALLENGE
from morphing_execute import stage
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args()
    c=problem_path(CHALLENGE);out=unique_run(CHALLENGE,'chatgpt-rebuild',a.out);work,_=stage(c,'chatgpt',out)
    manifest={r['repository_path']:r['sha256'] for r in load_json(c/'provenance-manifest.json')['files']}
    for src,dest in [('chatgpt/solution.json','best.json'),('chatgpt/evidence/archive/transfer.npz','archive/transfer.npz')]:
        check_sha(c/src,manifest[src]);p=work/dest;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(c/src,p)
    subprocess.run([sys.executable,'run.py','rebuild'],cwd=work,check=True)
    print('Archived policy rebuild only:',work)
if __name__=='__main__':main()
