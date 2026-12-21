"""Medium refinement: python lns_medium.py seed minutes  (starts from the logged elite solutions)"""
import csv
from solve_ls import *
from lns import *
def pool_from_logs(name,k,gap=1e-4):
    d={}
    for g in glob.glob(os.path.join(ROOT,'logs',f'{name}_evaluations*csv')):
        for r in csv.DictReader(open(g)):
            if r['score_days']!='inf' and r['physically_valid']=='1': d.setdefault(round(float(r['score_days']),5),r)
    out=[]
    for s in sorted(d): out.append((s,np.array(list(map(int,d[s]['permutation'].split())),np.int64),np.array([1 if str(i) in set(d[s]['exception_legs'].split()) else 0 for i in range(len(d[s]['permutation'].split()))],np.int8)))
    return out[:k]
if __name__=='__main__':
    seed,minutes=int(sys.argv[1]),float(sys.argv[2]);name='medium';el,P,C=instance(name);N=len(C);f=load_flat(name,N,('rH','rL','xLH','xHH'));u=official(name)
    log=Log(os.path.join(ROOT,'logs',f'medium_evaluations_lns{seed}.csv'));rng=np.random.default_rng(seed);el_=pool_from_logs(name,8);st=[0];t0=time.time();print('pool',[e[0] for e in el_],flush=True)
    def save(v,p,ex,tag):
        x=polish(C,P,p,ex,estimator(f));r=check(name,x,C,P,u) if x is not None else None;log.add(tag,r,v,st[0],p,ex);new=bool(r and r['physical'] and save_solution(name,x,r));return r,new
    k=0
    while time.time()-t0<minutes*60:
        i=k%len(el_) if k<len(el_) else int(min(rng.exponential(2),len(el_)-1));k+=1;v0,p,ex=el_[i]
        v,p2,x2,it,acc=lns(f.tab,p,ex,rng,40 if k<=len(el_) else 60,W=int(rng.choice([1500,4000,10000])),K=8,mlo=15,mhi=int(rng.choice([35,55])),stats=st,tol=float(rng.choice([1e-9,0.05])))
        r,new=save(v,p2,x2,'window_beam_LNS')
        print('%.0fs elite %d %.4f -> %.4f official %s it %d acc %d %s'%(time.time()-t0,i,v0,v,r and (round(r['score'],5),r['physical']),it,acc,'NEW GLOBAL' if new else ''),flush=True)
        if r and r['physical']: el_[i]=(min(r['score'],v0),p2,x2) if r['score']<=v0 else el_[i];el_.sort(key=lambda e:e[0])
