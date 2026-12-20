"""Independent audit of Mine the Belt: unmodified ESA evaluator and every route leg."""
import os,importlib.util,math,contextlib,io
import numpy as np
from common import check_sha
CHALLENGE='03-mining'
EVAL_SHA='51cc148f83585066d2202d4fc18e44484013076acac24931aff53176ca26c892'
DATA_SHA='3f11d48047989efc28d1a7a3faa900a6706ee860e4aa9fd515974f05da784df3'
def load_official(c):
    root=c/'problem';path=root/'mine_the_belt_official.py'
    check_sha(path,EVAL_SHA);check_sha(root/'data/spoc/mining/candidates.txt',DATA_SHA)
    spec=importlib.util.spec_from_file_location('spoc_mining_official',path)
    mod=importlib.util.module_from_spec(spec);cwd=os.getcwd()
    try:
        os.chdir(root);spec.loader.exec_module(mod)
    except ImportError as e:raise ImportError('Mine the Belt requires PyKEP 2.6.4; see its challenge-specific Conda instructions.') from e
    finally:os.chdir(cwd)
    return mod
def full_vector(doc,off=None):
    """Preserve the exact padded vector, or expand the ChatGPT compact route."""
    if isinstance(doc,list) and len(doc)==1 and isinstance(doc[0],dict):
        item=doc[0]
        if (item.get('problem'),item.get('challenge'))!=('mine-the-belt','spoc-mining'):raise ValueError('Wrong challenge/problem')
        doc=item['decisionVector']
    if isinstance(doc,list) and len(doc)==3 and all(isinstance(a,list) for a in doc):
        ids,a,s=doc
        if not (len(ids)==len(a)==len(s) and 2<=len(ids)<=10000 and all(float(v).is_integer() and 0<=v<10000 for v in ids) and len(set(ids))==len(ids)):raise ValueError('Invalid compact route')
        if off is None:raise ValueError('Official evaluator required to expand compact route')
        doc=off.convert_to_chromosome([*a,*s,*ids]).tolist()
    x=np.asarray(doc,dtype=float)
    if x.shape!=(30000,) or not np.isfinite(x).all():raise ValueError('Expected finite 30,000-entry decision vector')
    return x
def route(doc):
    x=full_vector(doc)
    a=x[:10000];s=x[10000:20000];ids=x[20000:]
    ii=np.flatnonzero((a!=0)|(s!=0))
    n=int(ii[-1]+1) if len(ii) else 1
    return ids[:n].tolist(),a[:n].tolist(),s[:n].tolist()
def audit_vector(c,doc):
    off=load_official(c);x=full_vector(doc,off);ids,a,s=route(x.tolist())
    n=len(ids);lb,ub=off.udp.get_bounds()
    bounds=bool(np.all(x>=lb) and np.all(x<=ub));perm=np.array_equal(np.sort(x[20000:]),np.arange(10000))
    if not bounds or not perm:raise ValueError('Full chromosome fails bounds or unique integer permutation')
    ids=list(map(int,ids));a=np.array(a);s=np.array(s)
    checks={'start_day_zero':bool(a[0]==0),'counted_stays_at_least_one_day':bool(np.all(s[1:]>=1)),'stays_in_bounds':bool(np.all((s>=0)&(s<=60))),'arrivals_by_deadline':bool(np.all(a<=1827)),'minimum_flight_time':bool(np.all(np.diff(a)-s[:-1]>=.1)),'all_ids_unique':len(set(ids))==n}
    if not checks['minimum_flight_time']:raise ValueError('Active route has a short or negative transfer')
    f=off.udp.fitness(x)
    fuel=1.;totals=np.zeros(4);deadline_totals=np.zeros(4);rows=[];reserve=[];dvsum=0.;start=off.T_START.mjd2000
    for i,body in enumerate(ids):
        mat=int(off.asteroid_materials[body]);mass=float(off.asteroid_masses[body]);dv=0.;tof=0.;amount=0.;within=0.
        if i:
            tof=float(a[i]-a[i-1]-s[i-1])
            r1,v1=off.asteroids[ids[i-1]].eph(start+a[i-1]+s[i-1]);r2,v2=off.asteroids[body].eph(start+a[i])
            lp=off.pk.lambert_problem(r1=r1,r2=r2,tof=tof*off.pk.DAY2SEC,mu=off.MU_TRAPPIST,cw=False,max_revs=0)
            dv=float(np.linalg.norm(np.subtract(v1,lp.get_v1()[0]))+np.linalg.norm(np.subtract(v2,lp.get_v2()[0])))
            fuel-=dv/off.DV_per_fuel;dvsum+=dv;reserve.append(fuel)
            amount=min(mass,float(s[i])/off.TIME_TO_MINE_FULLY);within=min(mass,max(0.,min(float(s[i]),1827-float(a[i])))/off.TIME_TO_MINE_FULLY)
            totals[mat]+=amount;deadline_totals[mat]+=within
        before=fuel
        if i and mat==3:fuel=min(1.,fuel+amount)
        rows.append(dict(stop=i,asteroid_id=body,material_type=mat,mass=mass,arrival_day=float(a[i]),stay_days=float(s[i]),departure_day=float(a[i]+s[i]),flight_days=tof,delta_v_m_s=dv,tank_before_harvest=before,tank_after_harvest=fuel,harvest=amount,harvest_by_day_1827=within,total_0=float(totals[0]),total_1=float(totals[1]),total_2=float(totals[2])))
    obj=float(f[0]);eq=float(f[1]);ineq=float(max(f[2:]));matches=math.isclose(obj,-float(min(totals[:3])),rel_tol=0,abs_tol=1e-10)
    checks.update(full_chromosome_permutation=bool(perm),full_chromosome_bounds=bounds,all_transfers_fuel_feasible=all(g>=0 for g in reserve),official_constraints_feasible=eq==0 and ineq<=0,official_full_route_agrees=matches)
    counts=np.bincount([int(off.asteroid_materials[i]) for i in ids[1:]],minlength=4).tolist()
    return dict(official_fitness=obj,independent_full_route_fitness=-float(min(totals[:3])),feasible=all(checks.values()),checks=checks,constraint_equality=eq,max_inequality=ineq,stops_including_start=n,counted_visits=n-1,harvest_counts=counts,material_totals=totals[:3].tolist(),material_totals_by_day_1827=deadline_totals[:3].tolist(),fitness_if_harvest_truncated_at_day_1827=-float(min(deadline_totals[:3])),start_asteroid=ids[0],start_stay_days=float(s[0]),last_asteroid=ids[-1],last_material_type=rows[-1]['material_type'],last_arrival_day=float(a[-1]),last_stay_days=float(s[-1]),last_departure_day=float(a[-1]+s[-1]),min_arrival_fuel_reserve_m_s=min(reserve)*off.DV_per_fuel,final_tank_fraction=float(fuel),total_delta_v_m_s=dvsum,minimum_flight_days=float(min(np.diff(a)-s[:-1])),route=rows)
def summary(r):return {k:v for k,v in r.items() if k!='route'}
def comparison(r,meta,new=None,original=None):
    old=meta['result']['official_fitness'];v=r['official_fitness']
    ans=dict(archived_official_fitness=old,official_fitness_difference=v-old,same_official_fitness=math.isclose(v,old,rel_tol=0,abs_tol=1e-7),fitness_match_absolute_tolerance=1e-7)
    if new is not None and original is not None:
        i,a,s=route(new);j,b,t=route(original)
        ans.update(same_asteroid_order=i==j,same_active_schedule=(i,a,s)==(j,b,t))
    return ans
