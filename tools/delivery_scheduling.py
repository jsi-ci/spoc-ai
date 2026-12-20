"""Delivery Scheduling adapter: original official evaluator plus independent exact arithmetic.
No optimization is performed here. Native ordering of the submitted vector is preserved.
"""
from contextlib import contextmanager
from decimal import Decimal
from functools import lru_cache
import base64, importlib.util, json, os, math
from pathlib import Path
from common import check_sha

EVAL_SHA='15d206c41941d5310f877b5399d709bdf59d04403698906c6c8d2f1830588c7e'
DATA_SHA='19efd9d40f28441a79d6a5fb89586f511f3843d4276470ea2549fe2f02d33543'

@contextmanager
def cwd(path):
    prev=Path.cwd(); os.chdir(path)
    try: yield
    finally: os.chdir(prev)

@lru_cache(maxsize=4)
def evaluator(challenge_dir):
    problem=Path(challenge_dir)/'problem'
    data=problem/'data/spoc/scheduling/candidates.txt'
    source=problem/'evaluator.py'
    check_sha(source,EVAL_SHA); check_sha(data,DATA_SHA)
    os.environ.setdefault('MPLBACKEND','Agg')
    spec=importlib.util.spec_from_file_location('esa_delivery_scheduling_evaluator',source)
    module=importlib.util.module_from_spec(spec)
    with cwd(problem): spec.loader.exec_module(module)
    db=json.loads(data.read_text(),parse_float=Decimal)
    return module.udp,db

def triples(vector):
    return [tuple(map(int,vector[i:i+3])) for i in range(24,1044,3)]

def audit_vector(challenge_dir,vector):
    import numpy as np
    udp,db=evaluator(Path(challenge_dir))
    if len(vector)!=1044 or not all(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) for v in vector):
        raise ValueError('Expected 1,044 finite numeric decision variables')
    if any(v!=int(v) for v in vector[24:]): raise ValueError('All asteroid, station and opportunity IDs must be integer-valued')
    x=list(vector); arr=np.asarray(x); lb,ub=map(np.asarray,udp.get_bounds()); bounds=bool(np.all(lb<=arr) and np.all(arr<=ub))
    if not bounds: raise ValueError('Decision vector outside official bounds')
    ts=triples(x); identifiers_ok=sorted(a for a,s,k in ts)==list(range(1,341));
    y=[float(v) for v in udp.fitness(x)]; feasible=bool(identifiers_ok and y[1]==y[2]==0 and y[3]<=0 and y[4]<=0)
    totals=[[Decimal(0) for _ in range(3)] for _ in range(12)]
    for a,s,k in ts:
        if s and (a,s,k-1) in udp.flat_db:
            for i,v in enumerate(db[str(a)][str(s)][k-1][1:]):totals[s-1][i]+=Decimal(v)
    mass,station,material=min((v,i+1,'ABC'[j]) for i,row in enumerate(totals) for j,v in enumerate(row))
    wins=sorted(enumerate(zip(x[:24:2],x[1:24:2]),1),key=lambda p:p[1]); gap=min(b[1][0]-a[1][1] for a,b in zip(wins,wins[1:]));
    return dict(official_fitness=y[0],constraint_residuals=y[1:],in_bounds=bounds,feasible=feasible,delivered_asteroids=sum(s>0 for _,s,_ in ts),exact_min_material=str(mass),bottleneck_station=station,bottleneck_material=material,minimum_gap_days=round(gap,12),station_order=[i for i,_ in wins])

def reconstruct_chatgpt(challenge_dir,row):
    udp,_=evaluator(Path(challenge_dir)); d=base64.b64decode(row['assignment_base64'],validate=True)
    if len(d)!=340: raise ValueError('Expected 340 encoded bytes')
    ts={a:(a,b>>4,b&15) if b else (a,0,1) for a,b in enumerate(d,1)}
    return build_vector(udp,list(ts.values()),list(map(int,row['asteroid_order'].split())) if row['asteroid_order'] else None)

def build_vector(udp,ts,order=None):
    by={int(a):(int(a),int(s),int(k)) for a,s,k in ts}
    if len(by)!=len(ts): raise ValueError('Duplicate asteroid IDs')
    windows=[[80.,0.] for _ in range(12)]
    for a,s,k in by.values():
        if s:
            t=udp.flat_db[(a,s,k-1)][0]; windows[s-1]=[min(windows[s-1][0],t),max(windows[s-1][1],t)]
    if any(a>b for a,b in windows):raise ValueError('Empty station window')
    order=order or list(range(1,341));
    if sorted(order)!=list(range(1,341)):raise ValueError('Invalid asteroid row order')
    return sum(windows,[])+[v for a in order for v in by.get(a,(a,0,1))]

def reconstruct_claude(row):
    w=list(map(float,row['windows_T1i_T1f_to_T12f'].split()))
    ts=[tuple(map(int,t.split(':'))) for t in row['assignment_asteroid:station:opportunity'].split()]
    by={t[0]:t for t in ts};
    if len(by)!=len(ts):raise ValueError('Duplicate asteroid IDs')
    return w+[v for a in range(1,341) for v in by.get(a,(a,0,1))]

def parse_claude_solution(challenge_dir,line):
    fields=line.split(); ts=[tuple(map(int,t.split(':'))) for t in fields[19:]]
    udp,_=evaluator(Path(challenge_dir)); return build_vector(udp,ts)
