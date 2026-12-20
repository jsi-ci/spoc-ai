"""Use ESA's unmodified problem modules to score a vector, with strict bounds checks."""
import sys,time,json,os,csv,datetime
from pathlib import Path
import numpy as np
import importlib
root=Path(__file__).resolve().parent
def verify(name,v):
    cwd=os.getcwd()
    os.chdir(root/'official')
    sys.path.insert(0,str(root/'official'))
    try:
        udp=importlib.import_module(name.lower()).udp
        x=np.asarray(v)
        assert np.issubdtype(x.dtype, np.integer)
        lb,ub=map(np.asarray,udp.get_bounds())
        assert len(x)<=len(lb) and x[-1]==-1
        a=lb.copy()
        a[:len(x)]=x
        assert np.all(a>=lb) and np.all(a<=ub) and a.ndim==1
        end=np.flatnonzero(a==-1)[0]
        assert end%2==0
        score=float(udp.fitness(a)[0])
        target={tuple(p):t for p,t in zip(udp.target_cube_positions,udp.target_cube_types)}
        m=sum(int(target.get(tuple(p))==t) for p,t in zip(udp.final_cube_positions,udp.initial_cube_types))
        return score,m,end//2,a.tolist()
    finally:
        sys.path.pop(0)
        os.chdir(cwd)
if __name__=='__main__':
    t0=time.time();st=time.monotonic()
    with open(sys.argv[1],'x',newline='') as f:
        w=csv.writer(f);w.writerow(['evaluation','start_unix_s','elapsed_s','problem','source','matched','commands','score','moves'])
        for i,arg in enumerate(sys.argv[2:],1):
            name,path=arg.split('=',1)
            v=json.loads(Path(path).read_text())
            score,m,n,a=verify(name,v)
            w.writerow([i,t0,time.monotonic()-st,name,path,m,n,score,json.dumps(a[:2*n+1])]);f.flush()
            print(name,m,n,score,time.monotonic()-st,flush=True)
