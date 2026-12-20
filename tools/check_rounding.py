#!/usr/bin/env python3
"""Re-run only ChatGPT's final rounding-order DP on the archived canonical allocation.
This intentionally uses the saved allocation as input and is NOT the decisive MILP reproduction.
"""
import argparse,sys,time,json
from pathlib import Path
from common import CHALLENGE,challenge_path,unique_run,load_json,write_json
from delivery_scheduling import audit_vector,triples
from reproduce import stage,command

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args();c=challenge_path(CHALLENGE);run=unique_run(CHALLENGE,'chatgpt-rounding',a.out);work=stage(c,'chatgpt',run);t=time.time()
 command([sys.executable,str(work/'ordering.py'),str(c/'chatgpt/canonical.json'),str(run/'polish.csv')],work,run/'polish.log')
 x=load_json(run/'polish.json');y=load_json(c/'chatgpt/canonical.json');original=load_json(c/'chatgpt/solution.json');r=audit_vector(c,x)
 report=dict(scope='rounding-order substage only, canonical archived physical allocation used as input (not MILP)',result=r,physical_allocation_unchanged=x[:24]==y[:24] and sorted(triples(x))==sorted(triples(y)),matches_original_vector=x==original,elapsed_seconds=time.time()-t)
 write_json(run/'rounding-check.json',report);print(json.dumps(report,indent=2));return 0 if r['feasible'] and report['physical_allocation_unchanged'] and report['matches_original_vector'] else 2
if __name__=='__main__':sys.exit(main())
