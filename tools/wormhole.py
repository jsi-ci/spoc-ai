"""Independent ESA scoring and data integrity checks for Wormhole Transportation Network."""
import os,runpy
from pathlib import Path
import numpy as np
from common import ROOT,check_sha
CID='06-wormhole-transportation-network'
EVAL_SHA='2fbe1dd506a3d5989c97c05bc8533f5390b356820d158ce69927412d94ead098'
DATA_SHA='e256666a761b0f76234d43170196ab32901083382dbacdb4f8ea82b8e875f900'
DB=Path('data/spoc2/wormholes/database.npz')
def data_root():
    return ROOT/'data'/CID/'main'/'official'
def input_hashes():return {'evaluator':EVAL_SHA,'database':DATA_SHA}
def audit_vector(c,x):
    evaluator=c/'official/official.py';db=data_root()/DB
    check_sha(evaluator,EVAL_SHA)
    if not db.is_file():raise FileNotFoundError('Run python tools/prepare_wormhole_data.py first.')
    check_sha(db,DATA_SHA)
    old=Path.cwd()
    try:
        os.chdir(data_root());udp=runpy.run_path(str(evaluator))['udp']
        lo,hi=udp.get_bounds()
        a=np.asarray(x);valid=bool(a.shape==(len(lo),) and np.issubdtype(a.dtype,np.integer) and np.all(a>=lo) and np.all(a<=hi))
        if not valid:raise ValueError('Invalid decision vector bounds, shape or integer values.')
        padding=all(not any(q[q.index(0):]) if 0 in q else True for q in [x[i:i+500] for i in range(0,len(x),500)])
        score,e1,e2,w=map(float,udp.fitness(a))
        paths,_=udp._chromosome_to_paths(a)
        _,arrivals=udp._compute_arrival_gaps(paths)
        variances=udp._accumulate_variances(paths)*udp._fitness_scaling
        departures=[int(v) for path in paths for v in path[:-1]]
        return dict(official_fitness=score,constraint_residuals=[e1,e2,w],in_bounds=valid,zero_padding_valid=padding,feasible=bool(valid and padding and e1==e2==0 and w<=0),arrival_spread=float(max(arrivals)-min(arrivals)),total_jumps=len(departures),distinct_departure_nodes=len(set(departures)),bottleneck_ship=int(np.argmax(variances)),ships=[dict(ship=i,jumps=len(p)-1,arrival=float(arrivals[i]),scaled_variance=float(variances[i])) for i,p in enumerate(paths)])
    finally:os.chdir(old)
