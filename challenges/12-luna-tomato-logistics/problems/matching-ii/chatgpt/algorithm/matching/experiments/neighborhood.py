"""Fix agreement of local optima, then reoptimize their residual components."""
from pool import *
import scipy.optimize as opt
from scipy.sparse import coo_array
import warnings
warnings.filterwarnings("ignore",message="Unrecognized options detected")
def optimize(r,leader,neighbors,max_nodes):
    A=r.a[:,:3]+np.arange(3)*r.n
    x=np.logical_and.reduce([leader[2]]+[z[2] for z in neighbors])
    occupied=np.zeros(3*r.n,bool)
    occupied[A[x]]=1
    free=np.flatnonzero(~np.any(occupied[A],axis=1))
    R=A[free]; k=len(free)
    incidence=coo_array((np.ones(3*k),(R.ravel(),np.repeat(np.arange(k),3))),shape=(3*r.n,k)).tocsr()
    incidence=incidence[np.diff(incidence.indptr)>1]
    result=opt.milp(-r.a[free,3].astype(float),integrality=1,bounds=opt.Bounds(0,1),
        constraints=opt.LinearConstraint(incidence,-np.inf,1),
        options={'threads':1,'node_limit':max_nodes,'mip_rel_gap':0.,'time_limit':4,'disp':False})
    if result.x is None:
        print("No residual improvement available",k,flush=True)
        return leader
    y=x.astype(np.uint8)
    y[free]=np.rint(result.x).astype(np.uint8)
    v=r.evaluate(y,kind='neighborhood',parent=leader[1],others=[z[1] for z in neighbors],
            variables=k,status=result.status,nodes=result.mip_node_count,gap=result.mip_gap)
    if v<leader[0]:
        return v,r.tag+'#'+str(r.number),y
    return leader
if __name__=='__main__':
    r=Evolution(*sys.argv[1:3])
    parents=list(loadpool(r,sys.argv[3:]))
    leader=parents[0]
    nearby=[z for z in parents if 50<np.count_nonzero(z[2]!=leader[2])<750]
    print('nearby',[(z[0],z[1]) for z in nearby])
    for neighbor in nearby[:5]:
        leader=optimize(r,leader,[neighbor],500)
    if nearby: leader=optimize(r,leader,nearby[:8],500)
