"""Reproduce the official score, checks and timings for selected stored vectors."""
import argparse, csv, json, time, sys
from pathlib import Path
import numpy as np
from verify import verify
from gather import names

def expand(text):
    return [k for v in text.split() for k in divmod(int(v),6)]+[-1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path,help='new CSV file')
    parser.add_argument('--problem',choices=names,help='default is to verify all three best vectors')
    parser.add_argument('--evaluation',type=int,help='replay one evaluation from the consolidated CSV')
    args=parser.parse_args()
    base=Path(__file__).resolve().parent
    if args.evaluation and not args.problem:parser.error('select a problem for a numbered evaluation')
    start=time.time()
    st=time.monotonic()
    with args.out.open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['evaluation','start_unix_s','elapsed_s','problem','source','matched','commands','score','moves'])
        for i,name in enumerate([args.problem] if args.problem else names,1):
            if args.evaluation:
                src=base/'results'/f'{name}_evaluations.csv'
                with src.open() as data:
                    row=next(r for r in csv.DictReader(data) if int(r['evaluation'])==args.evaluation)
                vec=expand(row['move_codes'])
                expected=float(row['score'])
            else:
                src=base/'results'/f'{name}.json'
                vec=json.loads(src.read_text())
                expected=None
            score,m,n,full=verify(name,vec)
            writer.writerow([i,start,time.monotonic()-st,name,str(src.relative_to(base)),m,n,
                             score,json.dumps(full[:2*n+1])])
            f.flush()
            if expected is not None:assert abs(score-expected)<1e-13
            print(f'{name}   {m} matched   {n} commands   {score:.16f}',flush=True)

if __name__=='__main__':main()
