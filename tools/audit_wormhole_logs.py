"""Re-score the original Claude complete-fleet log after extracting the archive."""
import argparse,csv,os,runpy
from pathlib import Path
import numpy as np
from common import ROOT,problem_path,load_json,check_sha
from wormhole import CID,EVAL_SHA,DATA_SHA,DB,data_root

def audit():
    c=problem_path(CID,'main');a=load_json(c/'claude/log-audit.json')
    log=ROOT/a['merged_log'];check_sha(log,a['merged_log_sha256'])
    check_sha(c/'official/official.py',EVAL_SHA);check_sha(data_root()/DB,DATA_SHA)
    old=Path.cwd()
    try:
        os.chdir(data_root());udp=runpy.run_path(str(c/'official/official.py'))['udp']
        count=matches=0
        with log.open(newline='') as f:
            for row in csv.DictReader(f):
                paths=[np.array([int(n) for n in p.split()]) for p in row['paths_ships_0_to_11'].split('|')]
                if len(paths)!=12 or [len(p) for p in paths]!=list(map(int,row['hops_per_ship'].split())):raise ValueError('Malformed logged fleet')
                x=udp.convert_to_chromosome(paths);score,e1,e2,w=map(float,udp.fitness(x))
                expected=list(map(float,[row['score'],row['origin_violations'],row['path_violations'],row['window_constraint']]))
                count+=1
                if [score,e1,e2,w]==expected and bool(int(row['feasible']))==(e1==e2==0 and w<=0):matches+=1
        print(f'{matches}/{count} logged official scores and constraints match exactly.')
        return 0 if matches==count==a['merged_rows'] else 1
    finally:os.chdir(old)
if __name__=='__main__':raise SystemExit(audit())
