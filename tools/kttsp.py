"""Independent ESA checks of both KTTSP official instance copies and every transfer."""
import math,runpy
import numpy as np
from common import load_json,check_sha
CID='10-keplerian-tomato-traveling-salesperson'
IDS=('small','medium','large')
TARGETS={'small':49,'medium':181,'large':1051}
FILES={'small':'easy','medium':'medium','large':'hard'}

def input_hashes(c):
    result={}
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith('official/'):
            check_sha(c/rel,row['sha256']);result[rel]=row['sha256']
    return result

def official(c):
    input_hashes(c)
    import pykep
    if pykep.version!='2.6.4':raise RuntimeError('KTTSP reference evaluator requires the PyKEP 2.6.4 Conda package.')
    mod=runpy.run_path(str(c/'official'/(c.name+'.py')))
    udp=mod['udp']
    alt=mod['KTTSP'](str(c/'official/github'/(FILES[c.name]+'.kttsp')))
    if not np.array_equal(udp.tomato_orbital_parameters,alt.tomato_orbital_parameters):raise ValueError('Official orbit data disagree')
    return udp,alt

def decompose(c,x):
    n=TARGETS[c.name];k=n-1
    if not isinstance(x,list) or len(x)!=3*n-2 or not all(type(v) in (float,int) and math.isfinite(v) for v in x):raise ValueError('Wrong chromosome length or invalid value')
    d=x[:k];f=x[k:2*k];ids=x[2*k:]
    if not all(float(v).is_integer() for v in ids) or sorted(ids)!=list(range(n)):raise ValueError('Invalid target permutation')
    return d,f,list(map(int,ids))

def audit_vector(c,x):
    d,f,ids=decompose(c,x);udp,alt=official(c)
    bounds=all(all(a<=v<=b for a,v,b in zip(*[model.get_bounds()[0],x,model.get_bounds()[1]])) for model in (udp,alt))
    if not bounds:raise ValueError('Chromosome outside official bounds (either input copy)')
    score=d[-1]+f[-1];strict_min=max(udp.min_tof,alt.min_tof)
    # Strict schedule check is independent of the evaluator's 1e-6 day tolerance.
    waits=[d[0]]+[dd-(a+b) for a,b,dd in zip(d,f,d[1:])]
    platform=list(map(float,udp.fitness(x)));github=list(map(float,alt.fitness(x)))
    legs=[]
    for i,(a,b,dep,tof,wait) in enumerate(zip(ids,ids[1:],d,f,waits),1):
        dv=float(udp.compute_transfer(a,b,dep,tof))
        if not math.isfinite(dv):raise ValueError(f'No finite transfer {i}')
        legs.append(dict(leg=i,from_id=a,to_id=b,departure_d=dep,flight_d=tof,arrival_d=dep+tof,wait_d=wait,dv_m_s=dv,exception=int(dv>udp.dv_threshold)))
    regular=[r['dv_m_s'] for r in legs if not r['exception']]
    exceptions=[r for r in legs if r['exception']]
    constraints=all(fit[1:4]==[0,0,0] and fit[4]<=0 for fit in (platform,github))
    checks=dict(both_official_bounds=bounds,permutation_valid=True,both_official_constraints=constraints,both_official_scores_agree=platform[0]==github[0]==score,minimum_flight_respected=min(f)>=strict_min,strict_chronology=min(waits)>=-1e-12,within_mission_deadline=score<=min(udp.max_time,alt.max_time),exception_budget=len(exceptions)<=min(udp.n_dv_exception,alt.n_dv_exception),every_transfer_below_exception_limit=max(r['dv_m_s'] for r in legs)<=min(udp.dv_threshold_exception,alt.dv_threshold_exception))
    return dict(official_fitness=platform[0],github_data_fitness=github[0],derived_fitness=score,fitness_platform=platform,fitness_github=github,feasible=all(checks.values()),checks=checks,targets=len(ids),decision_dimension=len(x),solution_count=1,minimum_flight_days=min(f),minimum_flight_limit_days=strict_min,minimum_wait_days=min(waits[1:]),total_wait_days=sum(waits),total_flight_days=sum(f),total_delta_v_m_s=sum(r['dv_m_s'] for r in legs),exception_count=len(exceptions),max_regular_delta_v_m_s=max(regular) if regular else None,max_delta_v_m_s=max(r['dv_m_s'] for r in legs),exception_legs=[r['leg'] for r in exceptions],start_target=ids[0],end_target=ids[-1],transfers=legs)

def summary(r):return {k:v for k,v in r.items() if k!='transfers'}

def comparison(c,r,x,model='chatgpt'):
    old=load_json(c/model/'original-best.json');historical=old.get('x',old.get('decisionVector'));public=load_json(c/model/'metadata.json')['leaderboard']['best_official_fitness']
    a,b,i=decompose(c,x);u,v,j=decompose(c,historical)
    difference=r['official_fitness']-old['score']
    return dict(archived_official_fitness=old['score'],official_fitness_difference=difference,same_official_fitness=r['official_fitness']==old['score'],fitness_within_1e_8_days=abs(difference)<=1e-8,same_visit_order=i==j,same_decision_vector=x==historical,public_best=public,better_than_public_best=r['official_fitness']<public)
