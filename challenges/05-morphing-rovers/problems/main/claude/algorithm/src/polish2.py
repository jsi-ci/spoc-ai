"""Final polish on the exact mission score: block mutations (step size drawn from a learned distribution) mixed with localised
decision edits; candidates are abandoned early once they cannot recover. Strictly monotone in the true objective."""
import sys; sys.path.insert(0,'src'); from edit import *
src,key,run,T,seed,TEMP=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6])  # TEMP: initial annealing temperature in score units (0 = greedy)
rv.arch(ARCH); d=np.load(src); x=d[key].astype(np.float32).copy(); rv.features(x); lg=evlog.Log(run); e=Edit(x,seed); rg=e.rg; best=e.fit.mean(); lg.add(x,best,int((e.T>0).sum()),'polish2','clean','start from %s[%s]'%(os.path.basename(src),key))
rgm=lambda a,b:np.arange(a,b); B={'mask':rgm(0,484),'out':np.r_[rgm(*idx['WO']),rgm(*idx['BO'])],'wl4':np.r_[rgm(*idx['WL4']),rgm(*idx['BL4'])],'wr':rgm(*idx['WR']),'wl3':np.r_[rgm(*idx['WL3']),rgm(*idx['BL3'])],'wi':np.r_[rgm(*idx['WI']),rgm(*idx['BIN'])],'wl2':rgm(*idx['WL2'])}
SG=10**np.linspace(-4.5,-1.5,7); arms=[(n,s) for n in B for s in SG]+[('edit',0.)]*6; win=np.ones(len(arms)); tri=np.ones(len(arms))*10
n0=time.time(); last=n0; i=0; acc=0; sens=np.ones(30); start=best; vel=None
cur=best; bx=x.copy(); back=False; cand=[(best,x.copy())]  # near-best candidates for the official ranking
def save(): np.savez('data/best_%s.npz'%run,x=bx,f=best,arch=ARCH)
save(); print('start %.6f'%best,flush=True); fr0=e.fr.copy(); obj=e.obj(e.fit,e.fr).sum()
while time.time()-n0<T:
    p=win/tri; p=.8*p/p.sum()+.2/len(p); a=rg.choice(len(arms),p=p); n,s=arms[a]
    if vel is not None and rg.random()<.15: y=x+vel*np.float32(rg.uniform(.3,1.5)); rep='repeat last step'; a=None
    elif n=='edit': y,rep=e.propose(int(rg.integers(30)))
    else:
        id=B[n]; 
        if rg.random()<.6: id=rg.choice(id,max(1,int(len(id)*rg.choice([.01,.05,.2]))),replace=False)
        y=x.copy(); y[id]+=(rg.normal(size=len(id))*s*(np.sqrt((x[id]**2).mean())+1e-3)).astype(np.float32); rep='mutate %s n=%d rel_sigma=%.2g'%(n,len(id),s)
    for k in range(4): y[k*121+60]=max(y[k*121+60],1e-3)
    np.clip(y,-100,100,out=y); fit=e.fit.copy(); TT=e.T.copy(); ff=e.fr.copy(); od=np.argsort(-sens).astype(np.int32); fr_=(time.time()-n0)/T; tau=TEMP*(1-fr_)**2 if fr_<.85 else 0.
    if fr_>=.85 and not back: back=True; x=bx.copy(); e.x=x; e.refresh(); cur=best; obj=e.obj(e.fit,e.fr).sum(); vel=None; print('back to best %.6f for greedy finish'%best,flush=True); continue
    ok=L.rv_check(y,-1,e.fit,0.,fit,TT,ff,od); i+=1
    if a is not None: tri[a]+=1
    ch=abs(fit-e.fit)>1e-9; sens=.995*sens+.005*ch; tot=fit.mean()
    lg.add(y,tot,int((TT>0).sum()),'polish2','clean' if ok else 'clean (aborted early: partial score, worse than parent)',rep+' parent_best=%.6f'%best,'best_%s.npz'%run if ok and tot<best-1e-9 else '')
    if not ok or not (TT>0).all(): vel=None if a is None else vel; continue
    no=e.obj(fit,ff).sum()
    thr=cur+tau*rg.exponential() if tau>0 else cur
    if tot<=thr+1e-9 and (tau>0 or tot<cur-1e-9 or no<obj-1e-7):
        vel=y-x; 
        if a is not None: win[a]+=3 if tot<cur-1e-9 else .1
        x=y; e.x=x; e.fit=fit; e.T=TT; e.fr=ff; cur=tot; obj=no
        if tot<min(c[0] for c in cand)+6e-4 and all(abs(c[0]-tot)>1e-9 for c in cand): cand.append((tot,y.copy())); cand.sort(key=lambda c:c[0]); del cand[40:]
        if tot<best-1e-9: best=tot; bx=y.copy(); acc+=1; save()
    elif a is None: vel=None
    if i%4000==0: e.cov()
    if time.time()-last>120: last=time.time(); q=np.argsort(-(win/tri))[:4]; print('%.0fs evals %d best %.6f cur %.6f improved %d top %s'%(last-n0,i,best,cur,acc,[(arms[k][0],'%.0e'%arms[k][1],'%.4f'%(win[k]/tri[k])) for k in q]),flush=True); lg.flush()
save(); np.savez('data/cand_%s.npz'%run,x=np.array([c[1] for c in cand]),f=np.array([c[0] for c in cand])); lg.flush(); r=rv.ev(bx); print('final %.6f (recheck %.6f) from %.6f evals %d'%(best,r.f,start,i),np.round(r.fit,3),flush=True)
