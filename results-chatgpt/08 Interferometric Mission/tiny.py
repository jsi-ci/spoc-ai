"""Random feasible constellations until reaching the combinatorial optimum."""
import csv, time, sys
from pathlib import Path
import numpy as np
from problem import official,model,encode,cells,check,save

def tiny(out,seed=715):
    out.mkdir(exist_ok=True,parents=True)
    udp=official('tiny')
    A,B,C,_=model(udp)
    rng=np.random.default_rng(seed)
    optimum=-3*21/441
    with (out/'tiny.csv').open('x') as file:
        w=csv.writer(file)
        w.writerow(['evaluation','elapsed_s','score','grid','decision_vector'])
        start=time.time_ns()
        clock=time.perf_counter_ns()
        for i in range(1,100001):
            pool=rng.uniform(-.98,.98,(32,6))
            valid=pool[np.abs(pool@C.T).max(1)<.999]
            if len(valid)<5:
                raise RuntimeError('Insufficient feasible samples')
            x=(valid[:5]@B.T).T.ravel()
            val=check(udp,x)
            elapsed=(time.perf_counter_ns()-clock)*1e-9
            pattern=encode(cells(udp,x))
            w.writerow([i,format(elapsed,'.9f'),val,pattern,' '.join(map(str,x))])
            if abs(val-optimum)<1.e-14:
                print(i,val,elapsed)
                save(out/'tiny.json','tiny',x,val,grid=pattern,evaluation=i,elapsed_s=elapsed,start_unix_ns=start)
                return
    raise RuntimeError('No optimum reached')

if __name__=='__main__':
    tiny(Path(sys.argv[1]) if len(sys.argv)>1 else Path('run'))
