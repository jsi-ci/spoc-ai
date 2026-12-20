"""Quantum Communications Constellations: untouched ESA evaluator and independent set aggregation."""
import importlib.util, math, os, multiprocessing as mp
import numpy as np
from common import check_sha
CHALLENGE='04-quantum-communications-constellations'
EVAL_SHA='88637e1f28009364f4bdfba3f0e4334162d281353cbb6b6a8863017d03c69131'
DATA_SHA='aeab692283f60b9d0fcd2db7af480f2572176811d0c3cfceabac5bd94c17cd08'
REF=(1.2,1.4); SCALE=10000.
COLUMNS='a1 e1 i1 w1 eta1 a2 e2 i2 w2 eta2 S1 P1 F1 S2 P2 F2 r1 r2 r3 r4'.split()
LB=[1.06,0,0,0,1,2.,0,0,0,1,4,2,0,4,2,0,0,0,0,0]
UB=[1.8,.02,math.pi,2*math.pi,1000,3.5,.1,math.pi,2*math.pi,1000,10,10,9,10,10,9,99,99,99,99]
def vectors(doc):
    if not isinstance(doc,list) or len(doc)!=1 or not isinstance(doc[0],dict):raise ValueError('Expected one ESA submission entry.')
    q=doc[0]
    if (q.get('problem'),q.get('challenge'))!=('quantum-communications-constellations','spoc-2-quantum-communications-constellations'):raise ValueError('Wrong problem/challenge')
    x=q['decisionVector']
    if not 1<=len(x)<=100:raise ValueError('Expected 1 to 100 designs')
    return x
def bounds_ok(x):
    return len(x)==20 and all(isinstance(v,(int,float)) and math.isfinite(v) and l<=v<=u for v,l,u in zip(x,LB,UB)) and all(v==int(v) for v in x[10:]) and len(set(x[-4:]))==4
def pareto(points):
    best=REF[1];ret=[]
    for a,b in sorted(points):
        if math.isfinite(a) and math.isfinite(b) and a<REF[0] and b<best:ret.append((a,b));best=b
    return ret
def negative_hv(points):
    p=pareto(points)
    return -SCALE*math.fsum((a2-a)*(REF[1]-b) for (a,b),a2 in zip(p,[a for a,b in p[1:]]+[REF[0]]))
def load_official(c):
    root=c/'problem';path=root/'constellations_udp.py';check_sha(path,EVAL_SHA);check_sha(root/'data/spoc2/constellations/rovers.txt',DATA_SHA)
    spec=importlib.util.spec_from_file_location('spoc_quantum_official',path);mod=importlib.util.module_from_spec(spec);cwd=os.getcwd()
    try:
        os.chdir(root);spec.loader.exec_module(mod)
    except ImportError as e:raise ImportError('Quantum Communications Constellations requires PyKEP 2.6.4, SGP4, PyGMO, NetworkX and seaborn; see its environment file.') from e
    finally:os.chdir(cwd)
    return mod
_off=None
def _init(c):
    global _off
    _off=load_official(c)
def _evaluate(x):
    x=[float(v) for v in x[:10]]+[int(v) for v in x[10:]]
    return list(map(float,_off.udp.fitness(x)))
def audit_set(c,doc,workers=1):
    x=vectors(doc)
    for i,v in enumerate(x,1):
        if not bounds_ok(v):raise ValueError(f'Invalid bounds/integers/rover uniqueness at design {i}')
    mod=load_official(c)
    if workers>1:
        with mp.get_context('spawn').Pool(workers,initializer=_init,initargs=(c,)) as pool:values=pool.map(_evaluate,x)
    else:
        global _off
        _off=mod;values=list(map(_evaluate,x))
    rows=[]
    for i,(v,f) in enumerate(zip(x,values),1):
        if len(f)!=4 or not all(map(math.isfinite,f)):raise ValueError(f'Nonfinite evaluation {i}')
        rows.append(dict(member=i,J1=f[0],J2=f[1],rover_constraint=f[2],satellite_constraint=f[3],feasible=max(f[2:])<=0,satellite_count=int(v[10]*v[11]+v[13]*v[14])))
    good=[(r['J1'],r['J2']) for r in rows if r['feasible']]
    official=float(mod.combine_scores([list(p) for p in good]));ind=negative_hv(good)
    return dict(official_fitness=official,independent_negative_scaled_hypervolume=ind,aggregation_matches=math.isclose(official,ind,abs_tol=1e-8,rel_tol=0),feasible=all(r['feasible'] for r in rows),solution_count=len(x),nondominated_count=len(pareto(good)),min_rover_km=3000-max(r['rover_constraint'] for r in rows),min_satellite_km=50-max(r['satellite_constraint'] for r in rows),J1_range=[min(r['J1'] for r in rows),max(r['J1'] for r in rows)],J2_range=[min(r['J2'] for r in rows),max(r['J2'] for r in rows)],satellite_count_range=[min(r['satellite_count'] for r in rows),max(r['satellite_count'] for r in rows)],distinct_rover_sets=len({tuple(sorted(v[-4:])) for v in x}),members=rows)
def comparison(r,meta,new=None,original=None):
    old=meta['result']['official_fitness'];v=r['official_fitness']
    ans=dict(archived_official_fitness=old,official_fitness_difference=v-old,same_official_fitness=math.isclose(v,old,abs_tol=1e-5,rel_tol=0),fitness_match_absolute_tolerance=1e-5)
    if new is not None and original is not None:ans['same_decision_vector_set']={tuple(v) for v in vectors(new)}=={tuple(v) for v in vectors(original)}
    return ans
