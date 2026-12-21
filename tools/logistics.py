"""Independent ESA scoring and solution diagnostics for Luna Tomato Logistics."""
import contextlib,math,os,runpy,tempfile,sys
from pathlib import Path
import numpy as np
from common import ROOT,load_json,sha256,check_sha
CID='12-luna-tomato-logistics'
IDS=('matching-i','matching-ii','trajectory-matching')
DIMS={'matching-i':25000,'matching-ii':92103,'trajectory-matching':8400}

def hashes(c,prefix):
    h={}
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith(prefix):check_sha(c/rel,row['sha256']);h[rel]=row['sha256']
    return h

def input_hashes(c):return hashes(c,'official/')
def historical_hashes(c):return hashes(c,'chatgpt/evidence/historical/')

@contextlib.contextmanager
def evaluator(c,pid):
    input_hashes(c)
    with tempfile.TemporaryDirectory(dir=ROOT) as td:
        td=Path(td);target=td/'data/spoc4/ltl';target.parent.mkdir(parents=True)
        for f in (c/'official').glob('*.txt'):
            target.mkdir(exist_ok=True)
            # Copy immutable original files; no global cwd or external data dependency.
            import shutil
            shutil.copyfile(f,target/f.name)
        prev=Path.cwd()
        try:
            os.chdir(td)
            filename='trajectory_matching.py' if pid=='trajectory-matching' else 'matching_'+pid.split('-')[-1]+'.py'
            if pid=='trajectory-matching':
                import heyoka as hy,pykep as pk,gc
                if hy.__version__!='7.15.0' or pk.__version__.get('major')!=2 or pk.__version__.get('minor')!=6:raise RuntimeError('Use the pinned Heyoka and PyKEP 2.6.4 reference environment.')
                hy.set_nthreads(1)
                if hasattr(hy.llvm_state,'set_memcache_limit'):hy.llvm_state.set_memcache_limit(40*1024**2)
                if hasattr(hy.llvm_state,'set_diskcache_enabled'):hy.llvm_state.set_diskcache_enabled(False)
                gc.set_threshold(200,5,5)
            yield runpy.run_path(str(c/'official'/filename))
        finally:os.chdir(prev)

def unpack(c,pid,x):
    if not isinstance(x,list) or len(x)!=DIMS[pid] or not all(type(v) in (float,int) and math.isfinite(v) for v in x):raise ValueError('Unexpected vector dimension or nonfinite value')
    if pid!='trajectory-matching':
        a=np.array(x)
        if not np.all((a==0)|(a==1)):raise ValueError('Expected binary decisions')
        return a.astype(np.uint8)
    a=np.asarray(x,float).reshape(400,21)
    active=a[:,0]>=0
    if not active[0] or np.any(a[~active]!=-1):raise ValueError('Expected active transfers followed by original all-minus-one unused rows')
    a=a[active]
    if not all(np.all((a[:,i]>=0)&(a[:,i]<400)&(a[:,i]==np.floor(a[:,i]))) and len(set(a[:,i]))==len(a) for i in range(3)):raise ValueError('Expected unique integer IDs 0–399 in each active column')
    if not np.all(np.abs(a)<=sys.maxsize/2):raise ValueError('Outside official continuous bounds')
    if not np.all(a[:,19:]>0):raise ValueError('Expected strictly positive coast durations')
    return a

def matching_result(c,pid,x,udp):
    a=unpack(c,pid,x);edges=np.asarray(udp.edges);chosen=edges[a.astype(bool)]
    counts=[len(set(chosen[:,j])) for j in range(3)]
    feasible=all(n==len(chosen) for n in counts)
    score=float(udp.fitness(a.tolist())[0])
    exact=int(np.rint(chosen[:,3]*1000).astype(np.int64).sum())
    return dict(official_fitness=score,feasible=feasible,in_bounds=True,decision_dimension=len(a),selected=int(a.sum()),unique_ids=counts,exact_weight_thousandths=exact,exact_delivered_weight=exact/1000,arithmetic_agrees=abs(score+exact/1000)<1e-8 if feasible else score==0)

def trajectory_arithmetic(c,x):
    y=unpack(c,'trajectory-matching',x);rates=np.loadtxt(c/'official/LTL.txt',skiprows=1)
    mat=np.full((400,400),np.nan);mat[rates[:,0].astype(int),rates[:,1].astype(int)]=rates[:,2]
    assert np.isfinite(mat).all()
    V=3.84405e8/3.7567696752e5;days=y[:,19:].sum(1)*3.7567696752e5/86400
    delta=np.linalg.norm(y[:,10:19].reshape(-1,3,3),axis=2).sum(1)*V
    mass=np.exp(-delta/311/9.80665)*5000-500
    rate=mat[tuple(y[:,1:3].astype(int).T)];limit=(200-days)*rate;delivery=np.minimum(mass,limit)
    records=[dict(earth_id=int(r[0]),moon_id=int(r[1]),destination_id=int(r[2]),duration_days=float(t),delta_v_m_s=float(dv),available_mass_kg=float(m),rate_kg_per_day=float(q),capacity_kg=float(l),delivered_mass_kg=float(w),capacity_limited=bool(l<m),max_destination_rate_kg_per_day=float(mat[:,int(r[2])].max())) for r,t,dv,m,q,l,w in zip(y,days,delta,mass,rate,limit,delivery)]
    return dict(arithmetic_fitness=-float(delivery.sum()),decision_dimension=8400,selected=len(y),unique_ids=[len(y)]*3,in_bounds=True,positive_coasts=True,coasts_over_15_days=int(sum(days>15)),capacity_limited_transfers=int(sum(limit<mass)),duration_days_min=float(days.min()),duration_days_max=float(days.max()),duration_days_median=float(np.median(days)),delta_v_m_s_min=float(delta.min()),delta_v_m_s_max=float(delta.max()),total_delivered_mass_kg=float(delivery.sum()),all_nonnegative_delivery=bool(np.all(delivery>=0)),transfers=records)

def audit_vector(c,pid,x):
    if pid!='trajectory-matching':
        with evaluator(c,pid) as ns:return matching_result(c,pid,x,ns['udp'])
    r=trajectory_arithmetic(c,x);records=r['transfers']
    with evaluator(c,pid) as ns:
        udp=ns['udp'];validate=udp._validate_transfer;observed=[]
        def record(*args):
            result=validate(*args);observed.append(result);return result
        udp._validate_transfer=record
        try:score=float(udp.fitness(x)[0])
        finally:udp._validate_transfer=validate
        valid=len(observed)==r['selected'] and all(t is not False for t in observed)
        n=sum(t is not False for t in observed)
        official_sum=0.
        for rec,res in zip(records,observed):
            if res is False:rec['official_valid']=False;continue
            dv,days=res;official_mass=math.exp(-dv/311/float(ns['pk'].G0))*5000-500
            rec['official_valid']=True;rec['official_delta_v_m_s']=float(dv);rec['official_duration_days']=float(days)
            rec['official_mass_kg']=float(udp._real_tomatoe_mass(rec['moon_id'],rec['destination_id'],official_mass,days))
            official_sum+=rec['official_mass_kg']
        r.update(official_fitness=score,feasible=bool(valid and score<0 and r['all_nonnegative_delivery']),official_validated_transfers=n,official_calls=1,arithmetic_agrees=math.isclose(score,r['arithmetic_fitness'],abs_tol=1e-7,rel_tol=0),per_transfer_sum_agrees=math.isclose(score,-official_sum,abs_tol=1e-7,rel_tol=0) if valid else False)
    return r

def summary(r):return {k:v for k,v in r.items() if k!='transfers'}
def comparison(c,pid,r,x,model='chatgpt'):
    old=load_json(c/model/'metadata.json');ref=load_json(c/model/'solution.json');best=old['leaderboard']['best_official_fitness'];s=r['official_fitness'];a=old['result']['official_fitness']
    ans=dict(archived_official_fitness=a,public_best=best,same_official_fitness=s==a if a is not None else None,fitness_within_1e_8=math.isclose(s,a,abs_tol=1e-8,rel_tol=0) if a is not None else None,official_fitness_difference=s-a if a is not None else None,same_decision_vector=x==ref,better_than_public_best=s<best-1e-8,matched_public_best=math.isclose(s,best,abs_tol=1e-8,rel_tol=0))
    if pid!='trajectory-matching':ans['different_bits']=int(np.count_nonzero(np.array(x)!=np.array(ref)))
    else:
        z=np.asarray(x).reshape(-1,21);w=np.asarray(ref).reshape(-1,21);ans['same_assignment']=bool(np.array_equal(z[:,:3],w[:,:3]));ans['max_absolute_vector_difference']=float(np.max(np.abs(z-w)))
    return ans
