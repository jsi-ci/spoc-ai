"""Trappist Tour verification: original ESA physics plus independent 2D set aggregation."""
import csv,importlib.util,math,sys,contextlib,io
from pathlib import Path
from common import check_sha,load_json
CHALLENGE='02-trappist-tour'
EVAL_SHA='8a94c049e709c5b59d98062feeeb08f4ceab25ce026561161b508fb28a2c0f7e'
REF=(2500.,4000.)
def vectors(document):
    if not isinstance(document,list) or len(document)!=1 or not isinstance(document[0],dict):
        raise ValueError('Expected original ESA submission JSON (one problem and a decisionVector set)')
    d=document[0]
    if (d.get('problem'),d.get('challenge'))!=('trappist-tour','spoc-trappist-tour'):
        raise ValueError('Wrong problem/challenge in submission')
    x=d['decisionVector']
    if not 1<=len(x)<=100:raise ValueError('Expected 1 to 100 tours')
    return x
def bounds_ok(x):
    lb=[0.,.25,5.]+[0.,1.1,.001,5.]*6+[0.]*7
    ub=[1.,.75,2000.]+[2*math.pi,100.,.999,2000.]*6+[6.]*7
    return len(x)==34 and all(isinstance(v,(int,float)) and math.isfinite(v) and l<=v<=u for v,l,u in zip(x,lb,ub)) and sorted(x[27:])==list(range(7))
def pareto(points):
    best=REF[1];ret=[]
    for d,t in sorted(points):
        if math.isfinite(d) and math.isfinite(t) and d<REF[0] and t<best:
            ret.append((d,t));best=t
    return ret
def negative_hv(points):
    p=pareto(points)
    return -math.fsum((d2-d)*(REF[1]-t) for (d,t),d2 in zip(p,[d for d,t in p[1:]]+[REF[0]]))
def load_official(c):
    path=c/'problem/trappist_tour_udp.py';check_sha(path,EVAL_SHA)
    spec=importlib.util.spec_from_file_location('spoc_trappist_official',path)
    mod=importlib.util.module_from_spec(spec)
    try:spec.loader.exec_module(mod)
    except ImportError as e:raise ImportError('Trappist Tour requires the Conda PyKEP 2.6.4 and PyGMO environment; see its challenge report.') from e
    return mod
def audit_set(c,doc):
    x=vectors(doc);off=load_official(c)
    results=[]
    for i,v in enumerate(x,1):
        if not bounds_ok(v):raise ValueError(f'Invalid bounds/permutation for tour {i}')
        with contextlib.redirect_stdout(io.StringIO()):
            f=list(map(float,off.udp.fitness(v)))
        if len(f)!=4 or not all(math.isfinite(z) for z in f):raise ValueError(f'Invalid evaluator output for tour {i}')
        results.append({'member':i,'delta_v_m_s':f[0],'time_days':f[1],'eq_constraint':f[2],'star_constraint_m':f[3],'feasible':f[2]==0 and f[3]<=0})
    import numpy as np
    # Infeasible sets are rejected; area is computed only for feasible rows.
    points=[(r['delta_v_m_s'],r['time_days']) for r in results if r['feasible']]
    official=float(off.combine_scores([np.array(p) for p in points])); independent=negative_hv(points)
    return dict(official_fitness=official,independent_negative_hypervolume=independent,aggregation_matches=math.isclose(official,independent,rel_tol=0,abs_tol=1e-6),feasible=all(r['feasible'] for r in results),solution_count=len(x),nondominated_count=len(pareto(points)),members=results)
def historical_comparison(result,meta):
    archived=meta['result']['official_fitness'];new=result['official_fitness']
    return dict(archived_official_fitness=archived,official_fitness_difference=new-archived,same_official_fitness=math.isclose(new,archived,rel_tol=0,abs_tol=.001),fitness_match_absolute_tolerance=.001)
