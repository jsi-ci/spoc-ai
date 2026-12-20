"""Fetch the original SHA-pinned Wormhole instance using the delivered retrieval code."""
import os,runpy,shutil
from common import problem_path,check_sha
from wormhole import CID,EVAL_SHA,DATA_SHA,DB,data_root
def main():
    c=problem_path(CID,'main');d=data_root();d.mkdir(parents=True,exist_ok=True)
    check_sha(c/'official/official.py',EVAL_SHA)
    q=d/'official.py'
    if not q.exists():shutil.copy2(c/'official/official.py',q)
    old=os.getcwd()
    try:
        os.chdir(d);runpy.run_path(str(c/'chatgpt/algorithm/prepare.py'))['prepare']()
        check_sha(d/DB,DATA_SHA)
    finally:os.chdir(old)
    print('Official database verified:',d/DB)
if __name__=='__main__':main()
