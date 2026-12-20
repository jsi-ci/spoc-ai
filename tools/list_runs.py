#!/usr/bin/env python3
"""Locate optimization run reports, including reports from earlier directory conventions."""
import argparse,json,sys
from pathlib import Path
from common import ROOT,verification_command

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT/'runs',help='Directory containing run output (defaults to repository runs/)')
    a=parser.parse_args()
    if not a.root.is_dir():
        print('No optimization runs found. Execute the challenge optimization first.')
        return 0
    count=0
    for p in sorted(a.root.rglob('run.json')):
        try:
            d=json.loads(p.read_text(encoding='utf-8'))
            mode='quick' if d.get('quick') else 'full'
            stage=d.get('through','unknown')
            report=p.parent/'run-report.zip'
            kind=d.get('execution_kind') or ('exploratory reconstruction' if 'post-experiment orchestration' in d.get('scope','') else 'earlier report')
            print(f"{d.get('challenge','?')} / {d.get('problem_id','main')} / {d.get('model','?')} | {mode} | {stage} | {d.get('status','?')} | {kind}")
            if report.is_file():
                try:display=report.resolve().relative_to(ROOT)
                except ValueError:display=report.resolve()
                print(f'  {display}')
                print(f'  Verify:')
                print(f'  {verification_command(report)}')
            else:print(f'  Report not found: {report}')
            count+=1
        except (OSError,ValueError) as e:
            print(f'Skipped unreadable run metadata: {p}: {e}',file=sys.stderr)
    if not count:print('No optimization run metadata found. Execute the challenge optimization first.')
    return 0

if __name__=='__main__':sys.exit(main())
