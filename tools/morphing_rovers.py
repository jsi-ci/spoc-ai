"""Independently verify Morphing Rovers using the archived, unmodified ESA evaluator."""
import importlib.util, math, os
import numpy as np
from common import load_json, check_sha
CHALLENGE='05-morphing-rovers'
def input_hashes(c):
    rows=load_json(c/'provenance-manifest.json')['files']
    files={r['repository_path']:r['sha256'] for r in rows if r['repository_path'].startswith('problem/')}
    for rel,h in files.items():check_sha(c/rel,h)
    return files

def audit_vector(c,x,trajectories=False):
    import torch
    torch.set_num_threads(1)
    input_hashes(c);root=c/'problem'
    spec=importlib.util.spec_from_file_location('spoc_morphing_official',root/'official.py')
    mod=importlib.util.module_from_spec(spec);cwd=os.getcwd()
    try:
        os.chdir(root);spec.loader.exec_module(mod);u=mod.morphing_rover_UDP()
        v=np.asarray(x,dtype=np.float64);lb,ub=map(np.asarray,u.get_bounds())
        if v.shape!=lb.shape or not np.all(np.isfinite(v)):raise ValueError('Expected 19,133 finite scalar parameters')
        bounds=bool(np.all(v>=lb)&np.all(v<=ub));ints=bool(np.all(v[-7:]==np.rint(v[-7:])))
        if not bounds or not ints:raise ValueError('Decision vector violates official bounds or integer restrictions')
        f,d=u.pretty(v,verbose=False)
        rows=[];paths=[]
        for i in range(6):
            for j in range(5):
                r=d[i][j];xy=np.column_stack([r['x'],r['y']]);goal=mod.SCENARIO_POSITIONS[i][j][2:4].numpy()
                dist=float(np.linalg.norm(xy[-1]-goal));score=float(r['fitness'][0]);h,w=u.env.heightmap_sizes[i]
                reached=dist<=mod.SAMPLE_RADIUS and mod.MIN_BORDER_DISTANCE<=xy[-1,0]<=w-mod.MIN_BORDER_DISTANCE and mod.MIN_BORDER_DISTANCE<=xy[-1,1]<=h-mod.MIN_BORDER_DISTANCE
                rows.append(dict(map=i+1,scenario=j+1,fitness=score,reached=bool(reached),moves=len(xy)-1,remaining_distance=dist,morphs=int(np.count_nonzero(np.diff(r['mode'])))))
                if trajectories:paths.append(dict(map=i+1,scenario=j+1,start=xy[0].tolist(),target=goal.tolist(),x=r['x'],y=r['y'],mode=[int(i) for i in r['mode']]))
        score=float(f[0]);mean=math.fsum(r['fitness'] for r in rows)/30
        ans=dict(official_fitness=score,independent_mean_fitness=mean,aggregation_matches=math.isclose(score,mean,abs_tol=1e-6,rel_tol=0),in_bounds=bounds,integer_parameters_valid=ints,feasible=bounds and ints,decision_variables=len(v),samples_reached=sum(r['reached'] for r in rows),longest_mission_moves=max(r['moves'] for r in rows),scenarios=rows)
        if trajectories:ans['trajectories']=paths
        return ans
    finally:os.chdir(cwd)

def summary(r):return {k:v for k,v in r.items() if k not in ('scenarios','trajectories')}
def comparison(r,meta,new=None,original=None):
    old=meta['result']['official_fitness'];v=r['official_fitness']
    ans=dict(archived_official_fitness=old,official_fitness_difference=v-old,same_official_fitness=math.isclose(v,old,abs_tol=1e-6,rel_tol=0),fitness_match_absolute_tolerance=1e-6)
    if new is not None and original is not None:ans['same_decision_vector']=new==original
    return ans
