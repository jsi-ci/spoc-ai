"""Loading ESA's unmodified evaluator locally and building a search basis."""
import itertools
from pathlib import Path
import runpy
import json
import numpy as np
import scipy.signal
from scipy.optimize import linprog

IDS = dict(tiny='tiny-observatory-in-dro',dro='large-observatory-in-dro',halo='large-observatory-in-halo')
ROOT = Path(__file__).resolve().parent

def official(key):
    path = ROOT/'official'/(IDS[key]+'.py')
    return runpy.run_path(str(path))['udp']

def model(udp):
    A = udp.stms[:,:3].copy()
    A[1:] /= udp.inflation_factor
    A = np.vstack((A.reshape(9,6),np.eye(6)[3:]/10))
    r = np.array(list(itertools.combinations(range(12),6)))
    b = r[np.abs(np.linalg.det(A[r])).argmax()]
    B = np.linalg.inv(A[b])
    return A,B,A@B,b

def cells(udp,x):
    states = np.array(x).reshape(6,-1).T
    positions = np.array([((m @ (states*udp.scaling_factor).T).T[:,:3]/udp.scaling_factor)
                          for m in udp.stms])
    positions[1:] /= udp.inflation_factor
    y=(positions*udp.grid_size/2+udp.grid_size//2).astype(int)
    y[np.abs(positions).max(axis=2)>=1]=21
    return y.transpose(1,0,2).reshape(len(states),9)

def encode(solution):
    return ''.join(chr(65+int(i)) for i in np.ravel(solution))

def decode(string):
    return (np.frombuffer(string.encode('ascii'),dtype=np.uint8)-65).astype(int).reshape(-1,9)

def witness(udp,pattern):
    """Recover a robust float chromosome by maximizing the common safety margin within each cell."""
    A,B,C,_=model(udp)
    out=[]
    margins=[]
    g=udp.grid_size
    for p in pattern:
        lo=np.where(p==0,-1,(p-g//2)*2/g)
        hi=np.minimum(1,(p+1-g//2)*2/g)
        if p[6]==21:
            state=np.linalg.solve(A[:6],(hi[:6]+lo[:6])/2)
            assert np.max(abs(state[3:]))<10
            assert np.max(abs(A[6:9]@state))>1.00001
            margins.append(float(np.min(hi[:6]-lo[:6])/2))
            out.append(state)
            continue
        H=np.vstack((C,-C))
        h=np.r_[hi,np.ones(3),-lo,np.ones(3)]
        res=linprog([0]*6+[-1],np.c_[H,np.ones(len(h))],h,bounds=[(None,None)]*7,method='highs')
        assert res.success and res.x[-1]>0, (p,res)
        out.append(B @ res.x[:6])
        margins.append(float(res.x[-1]))
    x=np.array(out).T.ravel()
    assert np.array_equal(cells(udp,x),pattern)
    return x,min(margins)

def check(udp,x):
    lo,hi=udp.get_bounds()
    assert len(x)==len(lo) and np.isfinite(x).all() and (np.array(x)>=lo).all() and (np.array(x)<=hi).all()
    return float(udp.fitness(list(x))[0])

def save(path,key,x,score,**details):
    path.write_text(json.dumps(dict(problem=IDS[key],score=score,decisionVector=list(map(float,x)),**details),indent=2)+'\n')

def model_file(key):
    udp=official(key)
    A,B,C,b=model(udp)
    np.savez(ROOT/(key+'.npz'),A=A,B=B,C=C,b=b)

if __name__=='__main__':
    for key in ['dro','halo']:
        model_file(key)
