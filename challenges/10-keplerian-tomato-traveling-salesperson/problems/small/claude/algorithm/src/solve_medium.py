"""Medium: randomised beam search -> annealing -> exact polish, repeated.  python solve_medium.py seed minutes [beam_width]"""
import csv
from solve_ls import *
from bigbeam import beam
def med_cost(f,N):
    med=np.full((N,N),1e9);I,J=np.where(f.rid>=0)
    for i,j in zip(I,J):
        r=f.rid[i,j];o=f.D[f.off[r]:f.off[r]+f.len[r]:max(1,f.len[r]//400)];med[i,j]=np.mean(np.minimum(o,8.0))
    return np.sort(med,axis=0)
def beam_setup(f,el,sgn):
    N=len(el);low=el[:,0]<1e7;inc=np.degrees(el[:,2]);inc=inc if sgn>0 else 180-inc
    clu=np.where(low,np.round(inc/90).astype(int),-1);order=np.where(~low)[0];order=order[np.argsort(inc[order])]
    nbr=np.zeros((N,N),np.int64);nn=np.zeros(N,np.int64)
    for i in range(N):
        l=[j for j in range(N) if j!=i and (f.rid[i,j]>=0 or f.xid[i,j]>=0)];nbr[i,:len(l)]=l;nn[i]=len(l)
    return inc,low,clu,order,nbr,nn
if __name__=='__main__':
    seed,minutes=int(sys.argv[1]),float(sys.argv[2]);W=int(float(sys.argv[3])) if len(sys.argv)>3 else 60000
    name='medium';el,P,C=instance(name);N=len(C);f=load_flat(name,N,('rH','rL','xLH','xHH'));u=official(name);cand,nc=cand_lists(f,C)
    log=Log(os.path.join(ROOT,'logs',f'medium_evaluations_loop{seed}.csv'));ms=med_cost(f,N);S={s:beam_setup(f,el,s) for s in(1,-1)}
    rng=np.random.default_rng(seed);tot=0;t0=time.time();best=1e9;elite=[];k=0
    while time.time()-t0<minutes*60:
        k+=1;s=seed*100000+k
        if len(elite)<4 or rng.random()<0.65:
            sgn=1 if rng.random()<float(os.environ.get("PPLUS","0.85")) else -1;inc,low,clu,order,nbr,nn=S[sgn]
            al=rng.uniform(0.25,1.2);win=rng.uniform(5.5,9.7);xp=rng.uniform(0.5,5);lc=rng.uniform(.1,.3);ent=rng.uniform(.4,1.5);lw=rng.uniform(1,13);nz=rng.choice([0.02,0.1,0.3,0.6])
            cost=ms[:3].mean(0)*al*rng.uniform(0.85,1.15,N);cost[low]=lc
            p,v=beam(f.tab,inc,low,clu,order,cost,W,win,1,s,nz,nbr,nn,40,np.array([0.0,xp,0.0]),(clu==0),lw,ent);tot+=W*N*12
            if v<0: continue
            tag=f'beam(W={W},sgn={sgn},alpha={al:.2f},win={win:.1f},noise={nz})'
        else:                                      # perturb an elite solution
            v,p=elite[rng.integers(len(elite))];p=p.copy();tag='elite_restart'
        Ta=float(rng.choice([0.1,0.2,0.35,0.6]));it=5_000_000
        b,bp,cur,acc,nev=anneal(f.tab,p.copy(),5,cand,nc,Ta,0.01,it,s,3.0,10);tot+=nev
        if b<best+0.6 and not tag.startswith('elite'):
            b2,bp2,cur,acc,nev=anneal(f.tab,bp.copy(),5,cand,nc,0.15,0.01,2*it,s+7,3.0,10);tot+=nev
            if b2<b: b,bp=b2,bp2
        r,new=finalize(name,C,P,u,f,bp,log,f'{tag}+anneal(Ta={Ta})',b,tot)
        if r and r['physical'] and all(abs(b-e[0])>1e-6 for e in elite): elite=sorted(elite+[(b,bp.copy())],key=lambda e:e[0])[:12]
        if b<best-1e-6: best=b;print('%d %.0fs %s start %.3f -> %.4f official %s'%(k,time.time()-t0,tag,v,b,(r['score'],r['physical']) if r else None),'NEW GLOBAL' if new else '',flush=True)
    print('done',k,'rounds; elite',[round(e[0],3) for e in elite])
