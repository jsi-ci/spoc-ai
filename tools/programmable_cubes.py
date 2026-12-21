"""Independent ESA evaluation of Programmable Cubes sequences."""
import contextlib,importlib,os,sys,math
from pathlib import Path
import numpy as np
from common import load_json,check_sha
CID='07-programmable-cubes'
NAMES={'iss':'ISS','jwst':'JWST','enterprise':'Enterprise'}
FINAL_ROUNDS={'iss':240,'jwst':50,'enterprise':28}

def input_hashes(c):
    manifest=load_json(c/'provenance-manifest.json')
    out={}
    for entry in manifest['files']:
        rel=entry['repository_path']
        if rel.startswith('official/'):
            check_sha(c/rel,entry['sha256'])
            out[rel]=entry['sha256']
    return out

@contextlib.contextmanager
def evaluator(c):
    input_hashes(c)
    old=Path.cwd();official=c/'official';oldpath=sys.path[:]
    pid=c.name
    try:
        os.chdir(official);sys.path.insert(0,str(official))
        # Use the published module; keep the directory on the path through Numba calls.
        module=importlib.import_module(pid)
        if Path(module.__file__).resolve()!=official/(pid+'.py'):
            raise RuntimeError(f'Unexpected evaluator module {module.__file__}')
        if Path(sys.modules['CubeMoveset'].__file__).resolve()!=official/'CubeMoveset.py':
            # All three archived copies are byte-identical.
            from common import sha256
            if sha256(sys.modules['CubeMoveset'].__file__)!=sha256(official/'CubeMoveset.py'):
                raise RuntimeError('Unexpected cube moveset module')
        yield module
    finally:
        sys.path[:]=oldpath;os.chdir(old)

def audit_vector(c,x):
    """Check all coordinates, pad compact vectors, call official fitness, replay legality."""
    if not isinstance(x,list) or not x or any(type(v) is not int for v in x):
        raise ValueError('Expected a non-empty list of integer decision values')
    with evaluator(c) as module:
        udp=module.udp;lo,hi=map(np.asarray,udp.get_bounds())
        if len(x)>len(lo) or x[-1]!=-1 or len(x)%2!=1:
            raise ValueError('Invalid chromosome length or final terminator')
        a=lo.copy();a[:len(x)]=x
        if not (np.all(a>=lo) and np.all(a<=hi)):
            raise ValueError('Decision variable outside official bounds')
        end=int(np.flatnonzero(a==-1)[0])
        if end%2:raise ValueError('Terminator must be a cube ID')
        score=float(udp.fitness(a)[0])
        target={tuple(p):int(t) for p,t in zip(udp.target_cube_positions,udp.target_cube_types)}
        matched=sum(target.get(tuple(p))==int(t) for p,t in zip(udp.final_cube_positions,udp.initial_cube_types))
        n=int(udp.setup['num_cubes'])
        initial=np.load(udp.setup['path']+'/Initial_Config.npy')
        state=module.ProgrammableCubes(initial);invalid=[]
        for i in range(0,end,2):
            if state.apply_single_update_step(int(a[i]),int(a[i+1]))!=1:invalid.append(i//2)
        assert np.array_equal(state.cube_position,udp.final_cube_positions)
        # Recompute the published scalar from typed matches and issued commands.
        offset=float(udp.setup['fitness_offset']);max_cmds=int(udp.setup['max_cmds'])
        derived=-(.9*matched/n+.1*(1-end/2/max_cmds)-offset)/(1-offset)
        return dict(official_fitness=score,derived_fitness=derived,aggregation_matches=math.isclose(score,derived,rel_tol=0,abs_tol=1e-14),in_bounds=True,valid_terminator=True,feasible=not invalid,decision_dimension=len(lo),cube_count=n,typed_matches=int(matched),complete_typed_match=matched==n,commands=end//2,command_limit=max_cmds,legal_commands=end//2-len(invalid),illegal_command_indices=invalid)

def comparison(c,r,model='chatgpt'):
    m=load_json(c/model/'metadata.json');old=m['result']['official_fitness'];commands=m['original_reported_search']['commands']
    public=m['leaderboard']['best_official_fitness']
    return dict(archived_official_fitness=old,same_official_fitness=math.isclose(r['official_fitness'],old,abs_tol=1e-14,rel_tol=0),official_fitness_difference=r['official_fitness']-old,archived_commands=commands,command_difference=r['commands']-commands,better_than_public_best=r['official_fitness']<public)

def compact(x):return x[:x.index(-1)+1]
