"""Independent ESA validation of the three Torso Decompositions populations."""
import runpy
import numpy as np
from common import load_json,check_sha
CID='09-torso-decompositions'
IDS=('small','medium','large')
NODES={'small':1357,'medium':1399,'large':2426}

def manifest_hashes(c,prefix):
    hashes={}
    for e in load_json(c/'provenance-manifest.json')['files']:
        rel=e['repository_path']
        if rel.startswith(prefix):
            check_sha(c/rel,e['sha256']);hashes[rel]=e['sha256']
    return hashes

def input_hashes(c):return manifest_hashes(c,'official/')
def cache_hashes(c):return manifest_hashes(c,'chatgpt/evidence/caches/')

def hypervolume_score(pairs,n):
    """Negative union area of rectangles with reference point (n,n)."""
    width=n;area=0
    for w,t in sorted(pairs,key=lambda q:(q[1],q[0])):
        if w<width:
            area+=(n-t)*(width-w);width=w
    return -area

def audit_set(c,payload):
    # The original evaluator sets environment variables before importing torch.
    # Limit torch threads before any evaluation, as the delivered engine does.
    input_hashes(c)
    import torch
    torch.set_num_threads(1)
    mod=runpy.run_path(str(c/'official'/(c.name+'.py')))
    udp=mod['udp'];n=int(udp.n_nodes)
    if n!=NODES[c.name]:raise ValueError('Unexpected official graph size')
    if not isinstance(payload,list) or len(payload)!=1:raise ValueError('Expected original ESA single-item submission envelope')
    item=payload[0]
    if item.get('challenge')!='spoc-3-torso-decompositions' or item.get('problem')!=c.name+'-graph':raise ValueError('Wrong challenge or problem')
    vectors=item['decisionVector']
    if not 1<=len(vectors)<=20:raise ValueError('A population must contain 1–20 vectors')
    expected=set(range(n));pairs=[]
    for i,x in enumerate(vectors):
        if len(x)!=n+1 or any(type(v)!=int for v in x) or set(x[:-1])!=expected or not 0<=x[-1]<n:
            raise ValueError(f'Invalid permutation or threshold in vector {i+1}')
        w,t=map(int,udp.fitness(x))
        if not (0<=w<=501 and t==x[-1]):raise ValueError(f'Unexpected official fitness pair in vector {i+1}')
        pairs.append([w,t])
    official=float(mod['combine_scores'](np.asarray(pairs)))
    derived=hypervolume_score(pairs,n)
    # 501 is the official penalty (global elimination degree > 500).
    return dict(official_fitness=official,derived_fitness=derived,aggregation_matches=official==derived,in_bounds=True,feasible=all(w<=500 for w,t in pairs),vertices=n,solution_count=len(vectors),fitness_pairs=pairs)

def comparison(c,r,payload=None,model='chatgpt'):
    old=load_json(c/model/'original-best.json');original=load_json(c/model/'solutions.json')
    if model=='claude':old=dict(score=old['official_score'],fitness=old['width_threshold_pairs'])
    public=load_json(c/'chatgpt/metadata.json')['leaderboard']['best_official_fitness']
    return dict(archived_official_fitness=old['score'],same_official_fitness=r['official_fitness']==old['score'],same_ordered_fitness_pairs=r['fitness_pairs']==old['fitness'],same_fitness_pair_set=sorted(r['fitness_pairs'])==sorted(old['fitness']),same_decision_vector_set=sorted(payload[0]['decisionVector'])==sorted(original[0]['decisionVector']) if payload is not None else None,official_fitness_difference=r['official_fitness']-old['score'],public_best=public,better_than_public_best=r['official_fitness']<public)
