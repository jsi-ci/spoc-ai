"""Independent ESA scoring and discrete baseline analysis for Interferometric Mission."""
import math,runpy,hashlib
from pathlib import Path
import numpy as np
from common import load_json,check_sha
CID='08-interferometric-mission'
IDS={'tiny':'tiny-observatory-in-dro','dro':'large-observatory-in-dro','halo':'large-observatory-in-halo'}
CHAINS={'tiny':[],'dro':['dro_1','dro_5','dro_19'],'halo':['halo_7','halo_20','halo_29','halo_34','halo_37']}
PLANES=((0,1),(0,2),(1,2))
MATRIX_KEYS=('A','B','C','b')

def input_hashes(c):
    manifest=load_json(c/'provenance-manifest.json')
    hashes={}
    for e in manifest['files']:
        rel=e['repository_path']
        if rel.startswith('official/'):
            check_sha(c/rel,e['sha256']);hashes[rel]=e['sha256']
    return hashes

def official(c):
    input_hashes(c)
    import heyoka
    if heyoka.__version__!='3.2.0':raise RuntimeError('ESA reference environment requires heyoka 3.2.0; see the challenge setup.')
    return runpy.run_path(str(c/'official'/(IDS[c.name]+'.py')))['udp']

def cell_history(udp,x):
    states=np.asarray(x,dtype=float).reshape((6,-1)).T
    # Propagate with ESA's own state transition matrices; reproduce its cell quantization.
    states_scaled=states*udp.scaling_factor
    positions=np.array([(stm@states_scaled.T).T[:,:3]/udp.scaling_factor for stm in udp.stms])
    positions[1:]/=udp.inflation_factor
    visible=(np.max(positions,axis=2)<1)&(np.min(positions,axis=2)>-1)
    cells=np.full(positions.shape,21,dtype=int)
    cells[visible]=(positions[visible]*udp.grid_size/2+int(udp.grid_size/2)).astype(int)
    return cells,visible

def encode(cells):
    return ''.join(chr(65+int(i)) for i in cells.transpose(1,0,2).ravel())

def displacement_set(points,plane):
    a=plane[0];b=plane[1]
    projected={(int(p[a]),int(p[b])) for p in points}
    return {(p[0]-q[0],p[1]-q[1]) for p in projected for q in projected}

def audit_vector(c,x,udp=None):
    if udp is None:udp=official(c)
    lo,hi=map(np.asarray,udp.get_bounds())
    v=np.asarray(x,dtype=float)
    if v.shape!=lo.shape or not np.isfinite(v).all() or np.any(v<lo) or np.any(v>hi):
        raise ValueError('Chromosome dimension, finiteness or official bounds violation')
    score=float(udp.fitness(list(x))[0])
    cells,visible=cell_history(udp,v)
    g=int(udp.grid_size);dim=2*g-1
    epochs=[]
    for i,points in enumerate(cells):
        counts=[];fills=[]
        for plane in PLANES:
            displacements=displacement_set(points[visible[i]],plane)
            counts.append((len(displacements)-int((0,0) in displacements))//2)
            fills.append(len(displacements)/dim/dim)
        epochs.append(dict(epoch=i,visible_satellites=int(visible[i].sum()),distinct_nonzero_baselines_by_plane=counts,distinct_nonzero_baselines=sum(counts),plane_fill_factors=fills,sum_fill_factor=sum(fills)))
    derived=-min(e['sum_fill_factor'] for e in epochs)
    n=int(udp.n_sat)
    bound=-3*(n*(n-1)+1)/dim**2
    # The simple n-choose-2 pair bound is informative and tight for Tiny only.
    return dict(official_fitness=score,derived_fitness=derived,aggregation_matches=math.isclose(score,derived,rel_tol=0,abs_tol=1e-14),in_bounds=True,feasible=True,satellites=n,decision_dimension=len(lo),grid_width=g,epochs=epochs,bottleneck_epochs=[e['epoch'] for e in epochs if math.isclose(e['sum_fill_factor'],-derived,rel_tol=0,abs_tol=1e-14)],grid=encode(cells),theoretical_pair_bound=bound if c.name=='tiny' else None,pair_bound_attained=math.isclose(score,bound,rel_tol=0,abs_tol=1e-14) if c.name=='tiny' else None)

def comparison(c,r,x=None,model='chatgpt'):
    old=load_json(c/model/'original-best.json')
    if model=='claude':
        result=load_json(c/model/'official-verification.json')
        old=dict(score=old['fitness'],decisionVector=old['x'],grid=result['grid'])
    public=load_json(c/model/'metadata.json')['leaderboard']['best_official_fitness']
    return dict(archived_official_fitness=old['score'],same_official_fitness=math.isclose(r['official_fitness'],old['score'],abs_tol=1e-14,rel_tol=0),official_fitness_difference=r['official_fitness']-old['score'],same_grid=r['grid']==old['grid'],same_decision_vector=x==old['decisionVector'] if x is not None else None,public_best=public,better_than_public_best=r['official_fitness']<public-1e-14,matched_public_best=math.isclose(r['official_fitness'],public,rel_tol=0,abs_tol=1e-14))

def array_hash(a):
    a=np.asarray(a)
    h=hashlib.sha256();h.update(str(a.shape).encode());h.update(a.dtype.str.encode());h.update(a.tobytes(order='C'))
    return h.hexdigest()

def archived_matrix_hashes(c,key):
    rel=f'chatgpt/evidence/{key}.npz';manifest=load_json(c/'provenance-manifest.json')
    check_sha(c/rel,next(row['sha256'] for row in manifest['files'] if row['repository_path']==rel))
    with np.load(c/rel,allow_pickle=False) as data:return {k:array_hash(data[k]) for k in MATRIX_KEYS}
