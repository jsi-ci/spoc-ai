"""Reconstruct max-margin orbital states and evaluate with ESA's UDP."""
import time, csv, sys, json, glob
from pathlib import Path
from problem import witness,check,save,decode,official

def evaluate(key,grid,out,source,expected,filename):
    udp=official(key)
    x,margin=witness(udp,decode(grid))
    start=time.time_ns()
    clock=time.perf_counter_ns()
    score=check(udp,x)
    elapsed=(time.perf_counter_ns()-clock)/1e9
    path=out/(filename+'.csv')
    with path.open('x') as file:
        w=csv.writer(file)
        w.writerow(['evaluation','elapsed_s','score','grid','decision_vector','start_ns','source'])
        w.writerow([1,format(elapsed,'.9f'),score,grid,' '.join(map(str,x)),start,source])
    print(key,source,score,margin,elapsed,flush=True)
    assert abs(score-expected)<1e-14
    save(out/(filename+'.json'),key,x,score,grid=grid,min_margin=margin,source=source,
         start_unix_ns=start,elapsed_s=elapsed)

def champion(key,folder):
    rows=[json.loads(path.read_text()) for path in folder.glob(key+'_*.best')]
    return min(rows,key=lambda a:a['score'])

if __name__=='__main__':
    folder,out,tag=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
    out.mkdir(exist_ok=True,parents=True)
    for key in sys.argv[4:] or ['dro','halo']:
        row=champion(key,folder)
        evaluate(key,row['grid'],out,key+'_'+row['run']+'#'+str(row['evaluation']),row['score'],key+tag)
