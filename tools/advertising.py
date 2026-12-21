"""Independent ESA scoring and clipped waveform checks for Luna Tomato Advertising."""
import math,runpy
import numpy as np
from common import load_json,check_sha
CID='11-luna-tomato-advertising'

def hashes(c,prefix):
    result={}
    for row in load_json(c/'provenance-manifest.json')['files']:
        rel=row['repository_path']
        if rel.startswith(prefix):
            check_sha(c/rel,row['sha256']);result[rel]=row['sha256']
    return result

def input_hashes(c):return hashes(c,'official/')
def historical_hashes(c):return hashes(c,'chatgpt/evidence/historical/')

def official(c):
    input_hashes(c)
    import heyoka
    if heyoka.__version__!='7.15.0':raise RuntimeError('Install the original Heyoka 7.15.0 environment.')
    return runpy.run_path(str(c/'official/esa_udp.py'))['udp']

def vector(pairs):
    x=[0.0]*4674
    for j,p in pairs:
        if type(j)!=int or not 0<=j<779 or type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=math.tau or x[j]>=5:raise ValueError('Invalid orbit or phase')
        x[779+5*j+int(x[j])]=float(p);x[j]+=1
    return x

def active(x):
    if not isinstance(x,list) or len(x)!=4674 or not all(type(v) in (float,int) and math.isfinite(v) for v in x):raise ValueError('Expected finite 4674-entry vector')
    if not all(float(k).is_integer() and 0<=k<=5 for k in x[:779]):raise ValueError('Invalid orbit counts')
    if not all(0<=p<=math.tau for p in x[779:]):raise ValueError('Invalid phase bounds')
    pairs=[(j,x[779+5*j+i]) for j in range(779) for i in range(int(x[j]))]
    if vector(pairs)!=x:raise ValueError('Unexpected nonzero inactive slots')
    return pairs

def audit_vector(c,x,udp=None):
    if udp is None:udp=official(c)
    pairs=active(x);v=np.asarray(x,float);lo,hi=map(np.asarray,udp.get_bounds())
    if not np.all((v>=lo)&(v<=hi)):raise ValueError('Outside official bounds')
    (score,),k,mse=udp.fitness(v,postprocess=True)
    a,b=udp._decode_chromosome(v);matrix=udp._build_occultation_matrix(a,b);y=udp.target_signal
    pred=np.clip(matrix@np.ones(matrix.shape[1]),0,1);error=(pred-y)**2
    derived=float(error.mean());expected=len(pairs) if derived<=udp.mse_thresh else 3895+1000*(math.sqrt(derived)-math.sqrt(udp.mse_thresh))
    return dict(official_fitness=float(score),mse=float(mse),derived_mse=derived,squared_error=float(error.sum()),error_limit=float(udp.mse_thresh),squared_error_limit=float(udp.mse_thresh*len(y)),error_margin=float(udp.mse_thresh-derived),score_agrees=math.isclose(float(score),expected,abs_tol=1e-10,rel_tol=0),mse_agrees=math.isclose(float(mse),derived,abs_tol=1e-14,rel_tol=0),in_bounds=True,feasible=bool(mse<=udp.mse_thresh),spacecraft=int(k),fleet_count_matches=int(k)==len(pairs),unique_orbits=sum(q>0 for q in x[:779]),max_per_orbit=int(max(x[:779])),spacecraft_by_family=dict(dro=sum(j<188 for j,p in pairs),lyapunov=sum(188<=j<479 for j,p in pairs),axial=sum(j>=479 for j,p in pairs)),target_samples=len(y),target_on_samples=int(y.sum()),decision_dimension=len(x),waveform=dict(days=udp.t.tolist(),target=y.tolist(),reconstruction=pred.tolist(),squared_error=error.tolist()))

def summary(r):return {k:v for k,v in r.items() if k!='waveform'}

def comparison(c,r,x,model='chatgpt'):
    old=load_json(c/model/'metadata.json')['result'];archived=load_json(c/model/'solution.json')
    public=load_json(c/model/'metadata.json')['leaderboard']['best_official_fitness']
    return dict(archived_official_fitness=old['official_fitness'],archived_mse=old['mse'],same_official_fitness=r['official_fitness']==old['official_fitness'],mse_difference=r['mse']-old['mse'],same_mse=math.isclose(r['mse'],old['mse'],rel_tol=0,abs_tol=1e-12),same_fleet_counts=x[:779]==archived[:779],same_decision_vector=x==archived,same_unordered_fleet=sorted(active(x))==sorted(active(archived)),better_than_public_best=r['official_fitness']<public,matched_public_best=r['official_fitness']==public,public_best=public)
