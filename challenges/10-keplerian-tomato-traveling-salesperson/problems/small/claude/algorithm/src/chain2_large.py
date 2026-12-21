"""Large: independent optimisation of the second chain (up to 167 deg), then final clusters, then window LNS.
python chain2_large.py seed minutes start.npy"""
from solve_large import *
if __name__=='__main__':
    seed,mins=int(sys.argv[1]),float(sys.argv[2]);rng=np.random.default_rng(seed);t0=time.time()
    S=Sub('large_all',lambda inc,low:inc<1e9);cand,nc=S.cands();R=Runner(S,Log(os.path.join(ROOT,'logs',f'large_evaluations_chain{seed}.csv')));T=np.empty(S.n);n=S.n
    c=[(fwdx(S.f.tab,p.astype(np.int64),ex.astype(np.int8),T),p.astype(np.int64),ex.astype(np.int8)) for p,ex in np.load(sys.argv[3])];c.sort(key=lambda a:a[0]);b0,p,ex=c[0]
    ex=respare(S,p,ex);sp=spare_of(S,p,ex);b0=fwdx(S.f.tab,p,ex,T);gi=np.round(S.inc[p]/90);e=int(np.where(S.low[p]&(gi==2))[0].min());e2=n;prev=int(np.where(S.low[p]&(gi==1))[0].max())+1
    lim=167.0;front=S.inc[p]<lim;ref=T[np.where(front&~S.low[p])[0].max()];h9=[k for k in range(prev,e) if np.abs(S.inc[p[k]]-90)<2.4]
    print('spare leg inc',np.round(S.inc[list(sp)],1) if sp[0]>=0 else None);print('start %.3f reference: chain done %.2f'%(b0,ref),flush=True);pool=[];i=0
    while time.time()-t0<mins*60*float(sys.argv[4]):
        i+=1;k=int(rng.integers(prev+4,prev+max(len(h9)-4,6)));ids=p[k:e];ids=np.concatenate(([ids[0]],[a for a in ids[1:] if S.inc[a]<lim])).astype(np.int64);V=S.view(ids);V.rings([T[k]]*6,[float(rng.uniform(8,20))]*6);V.exempt(float(rng.uniform(1.6,3.2)),int(rng.integers(1,3)));pi,w=V.hk(float(rng.uniform(.12,.55)))
        t=time.time();q,v=V.rbeam(int(rng.choice([3000,10000,30000])),pi,float(rng.uniform(.25,1.2)),float(rng.uniform(8.8,9.95)),9,float(rng.uniform(12,30)),int(rng.integers(1<<30)),float(rng.choice([.02,.1,.3,.6])),0.,maxch=14,start_node=0,t_start=T[k]);tb=time.time()-t
        if v<0:
            if V.n+v>12: continue
            q,_=complete(V,q)
        h=np.concatenate((p[:k],ids[q])).astype(np.int64);b,h,cur,acc,nex,nev=anneal_big(S.f.tab,h,sp[0],sp[1],cand,nc,float(rng.choice([.2,.4,.8])),0.003,3000000,int(rng.integers(1<<30)),10,k-10,len(h)-2,300,0.03);R.st[0]+=nev
        if b>300 or S.inc[h[-1]]<161: continue
        b2,h,x,it,acc=lns(S.f.tab,h,exflags(S,h,sp),rng,8,W=2000,K=8,mlo=12,mhi=45,k0=k-10,k1=len(h)-2,temp=0.15,stats=R.st,NX=4)
        pool.append((b2,h,x));print('%.0fs #%d cut %.1f beam %.2f (%.0fs) sa %.3f lns %.3f end %.1f'%(time.time()-t0,i,T[k],v,tb,b,b2,S.inc[h[-1]]),'*' if b2<=min(a[0] for a in pool) else '',flush=True)
    pool.sort(key=lambda a:a[0]);print('top',[round(a[0],3) for a in pool[:8]],'reference',ref,flush=True);full=[];np.save(os.path.join(ROOT,'work',f'chain2pool_{seed}.npy'),np.array([[h,x] for b,h,x in pool[:6] if len(h)==len(pool[0][1])]))
    for b,h,x in pool[:4]:
        t1=time.time();bb=None;dbg=0
        while time.time()-t1<mins*60*0.07:
            k=len(h)-int(rng.integers(1,12));TT=np.empty(len(h));fwdx(S.f.tab,h,x,TT);hs=set(h[:k].tolist());ids=np.concatenate((h[k:],[a for a in p[:e] if a not in hs and a not in set(h[k:].tolist())])).astype(np.int64)
            V=S.view(ids);V.rings([0,0,240,0,0,TT[k]+rng.uniform(0,3)],[7,7.5,7.5,28,25,rng.uniform(24,33)]);V.exempt(float(rng.uniform(1.6,3)),int(rng.integers(1,3)));pi,w=V.hk(float(rng.uniform(.15,.6)))
            q,v=V.rbeam(int(rng.choice([2000,8000,20000])),pi,float(rng.uniform(.3,1.3)),float(rng.uniform(9,9.9)),9,float(rng.uniform(10,24)),int(rng.integers(1<<30)),float(rng.choice([.01,.1,.3])),0.,maxch=14,start_node=0,t_start=TT[k])
            if v<0:
                if V.n+v>12:
                    if dbg<6:
                        dbg+=1;ms=np.array([a for a in range(V.n) if a not in set(q.tolist())]);print('  dead: n %d reached %d from t %.1f last %s missing<177 %s cluster %d'%(V.n,-v,TT[k],np.round(V.inc[q[-4:]],1),np.round(np.sort(V.inc[ms][V.inc[ms]<177.6]),1),int((V.inc[ms]>177.6).sum())),flush=True)
                    continue
                q,_=complete(V,q)
            y=np.concatenate((h[:k],ids[q])).astype(np.int64);b3,y,cur,acc,nex,nev=anneal_big(S.f.tab,y,sp[0],sp[1],cand,nc,0.15,0.003,2000000,int(rng.integers(1<<30)),10,k-10,len(y)-1,300,0.03);R.st[0]+=nev
            if dbg<6: dbg+=1;print('  try from %.1f: beam %.1f sa %.2f'%(TT[k],v,b3),flush=True)
            if bb is None or b3<bb[0]: bb=(b3,y)
        if bb is None or bb[0]>400: print(' no completion for',b);continue
        t2,o=low_sweep(S,bb[1][-1],p[e:e2],bb[0],rng,8)
        if o is None: print(' low sweep failed at',bb[0]);continue
        q=np.concatenate((bb[1],o)).astype(np.int64);x=respare(S,q,exflags(S,q,sp));v=fwdx(S.f.tab,q,x,T);full.append((v,q,x));print(' %.0fs chain %.3f cluster %.3f full %.3f'%(time.time()-t0,b,bb[0],v),flush=True)
    full.sort(key=lambda a:a[0]);full=full[:3];best=1e9
    while time.time()-t0<mins*60 and full:
        for j in range(len(full)):
            v,q,x=full[j];v,q,x,it,acc=lns(S.f.tab,q,x,rng,40,W=int(rng.choice([1500,4000])),K=8,mlo=12,mhi=int(rng.choice([30,50])),k0=prev-160,temp=float(rng.choice([0.03,0.1,0.25])),stats=R.st,big=0.05,Wbig=15000);x=respare(S,q,x);v=fwdx(S.f.tab,q,x,T);full[j]=(v,q,x);v+=50*max(int(x.sum())-5,0);r=None
            if v<best-1e-6: r,new=R.save(v,q,x,'chain_rebuild+anneal+window_LNS');best=v;np.save(os.path.join(ROOT,'work',f'chain_best_{seed}.npy'),np.array([[q,x]]))
            print('%.0fs full %d -> %.4f'%(time.time()-t0,j,v),r and (round(r['score'],5),r['physical']),flush=True)
        full.sort(key=lambda a:a[0]);full=full[:max(1,len(full)-1)]
