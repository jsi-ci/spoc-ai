"""Large: rebuild of the first chain (up to 77 deg) from cuts near the end of the first high cluster; the remaining
order is kept, the 90-deg low cluster is swept again at its new entry time, then window LNS repairs the joints.
python chain1_large.py seed minutes start.npy"""
from solve_large import *
if __name__=='__main__':
    seed,mins=int(sys.argv[1]),float(sys.argv[2]);rng=np.random.default_rng(seed);t0=time.time()
    S=Sub('large_all',lambda inc,low:inc<1e9);cand,nc=S.cands();R=Runner(S,Log(os.path.join(ROOT,'logs',f'large_evaluations_front{seed}.csv')));T=np.empty(S.n);n=S.n
    c=[(fwdx(S.f.tab,p.astype(np.int64),ex.astype(np.int8),T),p.astype(np.int64),ex.astype(np.int8)) for g in sys.argv[3].split(',') for p,ex in np.load(g)];c.sort(key=lambda a:a[0]);b0,p,ex=c[0]
    ex=respare(S,p,ex);sp=spare_of(S,p,ex);b0=fwdx(S.f.tab,p,ex,T);gi=np.round(S.inc[p]/90);prev=int(np.where(S.low[p]&(gi==0))[0].max())+1;lim=77.0
    c1=np.where((~S.low[p])&(S.inc[p]>2.4)&(S.inc[p]<lim))[0];ref=T[c1.max()];h0=np.where((~S.low[p])&(S.inc[p]<2.4))[0];kH=int(np.searchsorted(T,T[h0.max()]-9));iL=int(np.where(S.low[p]&(gi==1))[0].min());nf=max(5-int(ex[iL:].sum()),1);print('front exceptions allowed',nf);print('start %.3f spare %s reference: first chain done %.2f'%(b0,np.round(S.inc[list(sp)],1),ref),flush=True);pool=[];i=0
    while time.time()-t0<mins*60*0.45:
        i+=1;k=int(rng.integers(kH,h0.max()+2));hs=set(p[:k].tolist());ids=np.concatenate(([p[k]],[a for a in p[k+1:] if S.inc[a]<lim and not S.low[a] and a not in hs])).astype(np.int64)
        V=S.view(ids);V.rings([T[k]]*6,[float(rng.uniform(4,14))]*6);V.exempt(float(rng.uniform(1.6,3.2)),int(rng.integers(1,3)));pi,w=V.hk(float(rng.uniform(.12,.55)))
        q,v=V.rbeam(int(rng.choice([3000,10000,30000])),pi,float(rng.uniform(.25,1.2)),float(rng.uniform(8.8,9.95)),9,float(rng.uniform(12,30)),int(rng.integers(1<<30)),float(rng.choice([.02,.1,.3,.6])),0.,maxch=14,start_node=0,t_start=T[k])
        if v<0:
            if V.n+v>12: continue
            q,_=complete(V,q)
        h=np.concatenate((p[:k],ids[q])).astype(np.int64);s2=sp if (nf>1 and sp[0]>=0 and rng.random()<.4) else (-1,-1);b,h,cur,acc,nex,nev=anneal_big(S.f.tab,h,s2[0],s2[1],cand,nc,float(rng.choice([.2,.4,.8])),0.003,3000000,int(rng.integers(1<<30)),10,k-10,len(h)-2,300,0.03);R.st[0]+=nev
        if b>200 or S.inc[h[-1]]<70: continue
        x=exflags(S,h,s2);b2,h,x,it,acc=lns(S.f.tab,h,x,rng,8,W=2000,K=8,mlo=12,mhi=45,k0=k-10,k1=len(h)-2,temp=0.15,stats=R.st,NX=nf)
        pool.append((b2,h,x));print('%.0fs #%d cut %.1f beam %.2f sa %.3f lns %.3f'%(time.time()-t0,i,T[k],v,b,b2),'*' if b2<=min(a[0] for a in pool) else '',flush=True)
    pool.sort(key=lambda a:a[0]);print('top',[round(a[0],3) for a in pool[:8]],'reference',ref,flush=True);full=[];np.save(os.path.join(ROOT,'work',f'chain1pool_{seed}.npy'),np.array([[h,x] for b,h,x in pool[:6] if len(h)==len(pool[0][1])]))
    for b,h,x in pool[:4]:
        hs=set(h.tolist());tail=np.array([a for a in p if a not in hs]);l9=np.where(S.low[tail]&(np.round(S.inc[tail]/90)==1))[0];a0,a1=int(l9.min()),int(l9.max())+1
        sp2=spare_of(S,h,x);h1=np.concatenate((h,tail[:a0])).astype(np.int64);b1,h1,x1,it,acc=lns(S.f.tab,h1,exflags(S,h1,sp2),rng,25,W=2000,K=8,mlo=12,mhi=45,k0=len(h)-40,temp=0.1,stats=R.st,NX=nf)
        t2,o=low_sweep(S,h1[-1],tail[a0:a1],b1,rng,8)
        if o is None: print(' L90 failed from',b1);continue
        q=np.concatenate((h1,o,tail[a1:])).astype(np.int64);x=exflags(S,q,spare_of(S,h1,x1));v=fwdx(S.f.tab,q,x,T);print(' %.0fs chain1 %.3f before L90 %.3f after %.3f full %.3f'%(time.time()-t0,b,b1,t2,v),flush=True)
        v,q,x,it,acc=lns(S.f.tab,q,x,rng,40,W=2000,K=8,mlo=12,mhi=45,k0=len(h)-40,temp=0.1,stats=R.st);x=respare(S,q,x);v=fwdx(S.f.tab,q,x,T);print('    after LNS %.3f'%v,breakdown(S,q,x)[1],flush=True);full.append((v,q,x))
    full.sort(key=lambda a:a[0]);full=full[:3];best=1e9
    while time.time()-t0<mins*60 and full:
        for j in range(len(full)):
            v,q,x=full[j];v,q,x,it,acc=lns(S.f.tab,q,x,rng,40,W=int(rng.choice([1500,4000])),K=8,mlo=12,mhi=int(rng.choice([30,50])),k0=prev,temp=float(rng.choice([0.03,0.1,0.25])),stats=R.st,big=0.05,Wbig=15000);x=respare(S,q,x);v=fwdx(S.f.tab,q,x,T);full[j]=(v,q,x);v+=50*max(int(x.sum())-5,0);r=None
            if v<best-1e-6: r,new=R.save(v,q,x,'chain1_rebuild+anneal+window_LNS');best=v;np.save(os.path.join(ROOT,'work',f'front_best_{seed}.npy'),np.array([[q,x]]))
            print('%.0fs full %d -> %.4f'%(time.time()-t0,j,v),r and (round(r['score'],5),r['physical']),flush=True)
        full.sort(key=lambda a:a[0]);full=full[:max(1,len(full)-1)]
