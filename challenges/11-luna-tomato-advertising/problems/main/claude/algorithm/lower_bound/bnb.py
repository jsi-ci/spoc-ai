"""Exact branch-and-cut-and-price for: can K spacecraft reach <= UB mismatched samples?  (OFF hits charged per spacecraft)
bnb.py K UB tlim tag"""
import numpy as np, highspy, time, sys, subprocess, scipy.sparse as sp, pickle
K=int(sys.argv[1]); UB=float(sys.argv[2]); tlim=float(sys.argv[3]); tag=sys.argv[4]
import ctypes
LIB=ctypes.CDLL('./libsep.so'); CP=ctypes.POINTER(ctypes.c_float)
n=2710;PAD=16;L=10;S=n+2*PAD; INF=highspy.kHighsInf
tgt=np.array(open('inst.txt').read().split('\n')[2].split(),int); sg=np.zeros(S,int); sg[PAD:PAD+n]=np.where(tgt>0,1,-1)
on=np.flatnonzero(sg>0); m=len(on); offm=np.flatnonzero(sg<0)
def load(fn):
    b=open(fn,'rb'); M,nb,no=np.fromfile(b,np.int32,3); o=np.fromfile(b,np.int32,M); of=np.fromfile(b,np.int32,M+1); oo=np.fromfile(b,np.int32,M+1); p=np.fromfile(b,np.int16,nb).astype(int); ov=np.fromfile(b,np.int16,no).astype(int); ph=np.fromfile(b,np.float64,M); return o,of,oo,p,ov,ph
def genpool(v,mu,rcm,fn):
    v.astype(np.float64).tofile(f'{tag}_dual.f64'); subprocess.run(['./pool',f'{tag}_dual.f64',repr(float(mu)),str(rcm),'-1000','0',fn],check=True,capture_output=True); return load(fn)
def mats(P):
    o,of,oo,p,ov,ph=P; M=len(o); ln=np.diff(of); I=np.repeat(np.repeat(np.arange(M),ln),L); J=(p[:,None]+np.arange(L)).ravel(); A=sp.csr_matrix((np.ones(len(I),np.float32),(I,J)),shape=(M,S)); A.sum_duplicates(); A.data[:]=1
    return A[:,on].tocsr(), np.asarray(A[:,offm].sum(1)).ravel().astype(float)
class Model:
    def __init__(s,P):
        s.P=P; s.orb=P[0]; s.nb=np.diff(P[1]); s.A,s.oc=mats(P); s.Ac=s.A.tocsc(); s.M=len(s.orb); s.h=h=highspy.Highs(); h.setOptionValue('output_flag',False); h.setOptionValue('threads',1)
        for i in range(m): h.addRow(1.0,INF,0,[],[])
        h.addRow(-INF,float(K),0,[],[])
        for i in range(m): h.addCol(1.0,0,INF,1,[i],[1.0])
        s.coef=[]; s.ext=[]; s.order=[]; s.inlp=np.zeros(s.M,bool); s.colidx=[]; s.ncol=m; s.lpcol=[]; s.active=[]
    def addcols(s,js):
        for j in js:
            if s.inlp[j]: continue
            r=list(s.A.indices[s.A.indptr[j]:s.A.indptr[j+1]])+[m]; val=[1.0]*len(r)
            for i,c in enumerate(s.coef):
                if c[j]: r.append(m+1+i); val.append(float(c[j]))
            s.h.addCol(float(s.oc[j]),0,INF,len(r),np.array(r,np.int32),np.array(val)); s.inlp[j]=True; s.lpcol.append(j); s.colidx.append(s.ncol); s.ncol+=1
    def addrow(s,cf,lo,hi,extra=(),art=False):
        jj=np.array(s.lpcol,int); q=np.flatnonzero(cf[jj]) if len(jj) else []; idx=[s.colidx[z] for z in q]+list(extra); val=[float(cf[jj[z]]) for z in q]+[1.0]*len(extra)
        s.h.addRow(lo,hi,len(idx),np.array(idx,np.int32),np.array(val)); s.coef.append(cf); s.ext.append(list(extra)); ri=m+len(s.coef)
        if art: s.h.addCol(1000.0,0,INF,1,[ri],[1.0]); s.ncol+=1
        return ri
    def solve(s,cut=UB,tol=1e-3):
        for it in range(1000):
            s.h.run(); so=s.h.getSolution(); ob=s.h.getInfo().objective_function_value; d=np.array(so.row_dual); r=s.oc-s.A@d[:m]-d[m]
            for i in np.flatnonzero(d[m+1:]): r=r-d[m+1+i]*s.coef[i]
            neg=np.flatnonzero((r<-tol)&~s.inlp); mn=min(0,r[neg].min()) if len(neg) else 0; lb=ob+(K)*mn
            if lb>cut or len(neg)==0: break
            neg=neg[np.argsort(r[neg])]; s.addcols(np.r_[neg[:150],np.random.default_rng(it).permutation(neg)[:150]])
        x=np.array(so.col_value); s.x=x; s.u=x[:m]; s.xc=x[s.colidx]; s.d=d; s.r=r; return lb,ob
    def cuts(s,maxadd=150,minv=0.05,percap=4):
        nz=np.flatnonzero(s.xc>1e-6); jj=np.array(s.lpcol)[nz]; xx=s.xc[nz]; D=np.asarray(s.A[jj].todense()).astype(float); u=s.u
        key=np.round(np.vstack([D*xx[:,None],u[None,:]]),6).T; _,rep=np.unique(key,axis=0,return_index=True); cov=xx@D+u; rep=rep[np.abs(cov[rep]-1)<0.3]; Dr=D[:,rep]; n1=len(rep); cu=(cov[rep]).astype(np.float32); Df=np.ascontiguousarray(Dr.astype(np.float32)); xf=xx.astype(np.float32); cap=2000000; ov=np.empty(cap); oi=np.empty(3*cap,np.int32)
        c=LIB.sep(len(xx),n1,Df.ctypes.data_as(CP),xf.ctypes.data_as(CP),cu.ctypes.data_as(CP),ctypes.c_double(minv),cap,ov.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),oi.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
        oi=oi[:3*c].reshape(-1,3); q=np.argsort(-ov[:c])[:20000]; viol=[(ov[z],*oi[z]) for z in q]
        viol.sort(reverse=True); cnt=np.zeros(n1,int); ad=0
        for vv,i,j,k in viol:
            if max(cnt[i],cnt[j],cnt[k])>=percap: continue
            cnt[[i,j,k]]+=1; tr=[int(rep[i]),int(rep[j]),int(rep[k])]; nn=np.asarray(s.Ac[:,tr].sum(1)).ravel(); s.addrow(((nn+1)//2).astype(np.int8),2.0,INF,tr); ad+=1
            if ad>=maxadd: break
        return ad,(viol[0][0] if viol else 0)
    def groups(s,used,ncand=8):
        """candidate branching groups: dense orbits first, then sample pairs with joint weight near 1/2"""
        nz=np.flatnonzero(s.xc>1e-6); jj=np.array(s.lpcol)[nz]; xx=s.xc[nz]; out=[]
        for o in np.unique(s.orb[jj][(s.nb[jj]>=6)]):
            t=xx[(s.orb[jj]==o)&(s.nb[jj]>=6)].sum()
            if ('o',int(o)) not in used and 0.02<t<0.98: out.append((abs(t-0.5)-0.25*(o<188),('o',int(o))))
        D=np.asarray(s.A[jj].todense()).astype(float); key=np.round(D*xx[:,None],6).T; _,rep=np.unique(key,axis=0,return_index=True); Dr=D[:,rep]; P2=(Dr*xx[:,None]).T@Dr; np.fill_diagonal(P2,0); P2=np.triu(P2,1)
        far=np.abs(on[rep][:,None]-on[rep][None,:])>=L; sc=np.where(far,np.abs(P2-0.5),9); f=np.argsort(sc.ravel())[:4000]; seen=[]
        for z in f:
            a,b=int(rep[z//len(rep)]),int(rep[z%len(rep)])
            if any(abs(on[a]-on[p])+abs(on[b]-on[q])<14 for p,q in seen): continue
            seen.append((a,b)); 
            if ('p',a,b) not in used: out.append((sc.ravel()[z],('p',a,b)))
            if len(seen)>=ncand: break
        out.sort(key=lambda t:t[0]); return [g for _,g in out[:ncand]]
    def member(s,g):
        if g[0]=='o': return ((s.orb==g[1])&(s.nb>=6)).astype(np.int8)
        return (np.asarray(s.Ac[:,[g[1],g[2]]].sum(1)).ravel()>1.5).astype(np.int8)
if __name__=='__main__':
    t0=time.time(); v=np.load(f'dual_{K}.npy').astype(float) if __import__('os').path.exists(f'dual_{K}.npy') else np.zeros(S); mu=float(open(f'mu{K}.txt').read()) if __import__('os').path.exists(f'mu{K}.txt') else 0.0
    import os
    CP_=os.environ.get('POOLFILE')
    if CP_:
        P=load(CP_); print('custom pool',len(P[0])); M=Model(P); M.addcols(np.arange(len(P[0]))); lb,ob=M.solve(cut=1e9); v=np.zeros(S); v[on]=M.d[:m]; v[offm]=-1; mu=float(M.d[m])
    else: P=genpool(v,mu,6.0,f'{tag}_pool.bin'); print('pool',len(P[0]),flush=True)
    for rep in range(0 if CP_ else 6):
        M=Model(P); M.addcols(np.argsort(M.oc-M.A@v[on]-mu)[:2500]); lb,ob=M.solve(cut=1e9); v=np.zeros(S); v[on]=M.d[:m]; v[offm]=-1; mu=float(M.d[m]); P2=genpool(v,mu,-0.001,f'{tag}_chk.bin'); print('root LP',ob,'negative outside pool',len(P2[0]),'t %.0f'%(time.time()-t0),flush=True)
        P=genpool(v,mu,UB-lb+0.02 if len(P2[0])==0 else 6.0,f'{tag}_pool.bin')
        if len(P2[0])==0: break
    M=Model(P); M.addcols(np.argsort(M.oc-M.A@v[on]-mu)[:2500]); print('active',M.M,flush=True); lb,ob=M.solve(cut=1e9)
    for q in range(12):
        ad,mv=M.cuts(); lb,ob=M.solve(cut=1e9); keep=(M.r<=UB-lb+0.02).sum(); print('cut round',q,'lb %.3f added %d viol %.3f survivors %d/%d t %.0f'%(lb,ad,mv,keep,M.M,time.time()-t0),flush=True)
        if ad<8: break
    if lb>UB: print('TREE CLOSED at root: bound %.3f > %g'%(lb,UB)); sys.exit()
    # permanently drop columns that cannot be in any solution <=UB
    keepmask=M.r<=UB-lb+0.02; drop=np.flatnonzero(~keepmask); pickle.dump((keepmask,lb),open(f'{tag}_keep.pkl','wb'))
    def shrink(M,keep):
        o,of,oo,p,ov,ph=M.P; ids=np.flatnonzero(keep); ln=np.diff(of)[ids]; lo=np.diff(oo)[ids]; ix=np.concatenate([np.arange(of[i],of[i+1]) for i in ids]); ox=np.concatenate([np.arange(oo[i],oo[i+1]) for i in ids]).astype(int); PP=(o[ids],np.r_[0,np.cumsum(ln)],np.r_[0,np.cumsum(lo)],p[ix],ov[ox],ph[ids]); N=Model(PP); 
        inl=[j for j in range(len(ids)) if M.inlp[ids[j]]]
        return N,ids,inl
    # rebuild smaller model, keeping only binding cuts
    N,ids,inl=shrink(M,keepmask); lp=M.h.getLp(); 
    rowsv=np.array(M.h.getSolution().row_dual)[m+1:]; N.addcols(inl)
    nk=0
    for i in range(len(M.coef)):
        if abs(rowsv[i])>1e-7: N.addrow(M.coef[i][ids],2.0,INF,M.ext[i]); nk+=1
    M=N; lb,ob=M.solve(cut=1e9); print('reduced model cols %d cuts %d lb %.3f'%(M.M,nk,lb),flush=True)
    rows={}; nodes=0; best=1e9; sols=[]
    def setb(fix):
        for g,ri in rows.items():
            if g in fix: M.h.changeRowBounds(ri,*((1.0,INF) if fix[g] else (0.0,0.0)))
            else: M.h.changeRowBounds(ri,-INF,INF)
    def getrow(g):
        if g not in rows: rows[g]=M.addrow(M.member(g),-INF,INF,art=False); 
        return rows[g]
    closed=0
    st=[(lb,{})]; last=time.time()
    if os.environ.get('RESUME'): st=pickle.load(open(os.environ['RESUME'],'rb')); print('resumed open nodes',len(st),flush=True)
    while st:
        if time.time()-t0>tlim: print('TIME LIMIT open nodes',len(st),'min lb',min(a for a,_ in st)); pickle.dump(st,open(f'{tag}_open.pkl','wb')); break
        plb,fix=st.pop(); setb(fix); lb,ob=M.solve(); nodes+=1
        if lb>UB: closed+=1; continue
        frac=((M.xc>1e-6)&(M.xc<1-1e-6)).sum()
        if frac==0:
            js=[(int(M.orb[M.lpcol[i]]),float(M.P[5][M.lpcol[i]])) for i in np.flatnonzero(M.xc>0.5)]; print('INTEGER SOLUTION',ob,js,flush=True); sols.append((ob,js)); open(f'{tag}_sol.txt','a').write('%d %g '%(K,ob)+' '.join('%d:%.8f'%c for c in js)+'\n'); break
        if len(fix)<=3 or nodes%10==0:
            ad,mv=M.cuts(60,0.08)
            if ad: lb,ob=M.solve()
            if lb>UB: closed+=1; continue
        cand=M.groups(set(fix)); bestg=None
        # strong branching
        x_lb=lb; scs=[]
        for g in cand[:6 if len(fix)<4 else 4]:
            getrow(g); f1=dict(fix); f1[g]=1; setb(f1); a,_=M.solve(); f0=dict(fix); f0[g]=0; setb(f0); b,_=M.solve(); a=min(a,UB+3);b=min(b,UB+3); sc=(min(a,b)-x_lb)*3+max(a,b)-x_lb+(5 if a>UB or b>UB else 0)+(100 if a>UB and b>UB else 0); scs.append((sc,g,a,b))
            if a>UB and b>UB: break
        scs.sort(key=lambda t:-t[0]); sc,g,a,b=scs[0]
        ch=[(c,{**fix,g:s}) for s,c in ((1,a),(0,b)) if c<=UB]; closed+=2-len(ch); ch.sort(key=lambda t:-t[0]*0-len(t[1])*0-t[0]); st+=ch
        if time.time()-last>20 or len(fix)<4: last=time.time(); print('node %d depth %d lb %.3f branch %s -> in %.2f out %.2f | open %d closed %d lpcols %d rows %d t %.0f'%(nodes,len(fix),lb,g,a,b,len(st),closed,len(M.lpcol),len(M.coef),time.time()-t0),flush=True)
    else: print('TREE CLOSED: no %d-spacecraft solution with <= %g mismatches (per-column OFF charging). nodes %d time %.0f'%(K,UB,nodes,time.time()-t0))
