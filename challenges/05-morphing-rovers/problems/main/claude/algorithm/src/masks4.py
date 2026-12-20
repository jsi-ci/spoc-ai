"""Refine masks on exact-dynamics beam trajectories (each simulated step is one sample with its true mode)."""
import sys; sys.path.insert(0,'src'); from plan2 import *; import evlog
L.rv_beam.argtypes=[fp,C.c_int,C.c_int,C.c_float,rv.ip,fp]
def beam(m,N=200):
    x=np.zeros(rv.NP,np.float32); x[:484]=m; T=np.zeros(30,np.int32); tr=np.zeros((30,500,6),np.float32); L.rv_beam(x,N,17,3.,T,tr); return (np.mean(T/rv.TM) if (T>0).all() else 99),T,tr
def exsamples(T,tr,m):
    V=[];W=[];M=[]; f=m.reshape(4,121); fn=np.linalg.norm(f,axis=1)
    for s in range(30):
        for t in range(T[s]+1):
            x,y,a,k=tr[s,t,:4]; v=np.zeros(121,np.float32); L.rv_view(s//5,x,y,float(a),v); k=int(k); n=np.linalg.norm(v); lum=(2*fn[k]*n+9e-4)/(fn[k]**2+n*n+9e-4); c=f[k]@v/fn[k]/n; d=1-.5*np.sqrt(max(2-2*c,1e-9)); sp=1/(1+(2*(1-d*np.sqrt(lum)))**3); V.append(v); W.append(sp/rv.TM[s]/30); M.append(k)
    return np.array(V,np.float32),np.array(W,np.float32),np.array(M,np.int32)
if __name__=='__main__':
    setup(8,3,4); lg=evlog.Log('masks4'); first=True
    for n in sys.argv[2].split(','):
        m=np.load(n)['m'].astype(np.float32); best=9; tag=os.path.basename(n)[:-4]; mb=m.copy(); lr=.02
        if first: edges(m); print('corridor',L.p2_corridor(1.1,8.),flush=True); first=False
        for i in range(int(sys.argv[1])):
            t=time.time(); edges(m); v=solve(1,1.05,6.); b,T,tr=beam(m); lg.add(m,b,30,'mask_beam_refine','exact dynamics, beam-search controls (not a network)','%s it%d %s'%(tag,i,PL.desc(m)),'masks4_%s.npz'%tag if b<best else '')
            if b<best: best=b; mb=m.copy(); np.savez('data/masks4_%s.npz'%tag,m=m,s=b)
            V,W,M=exsamples(T,tr,m); m2,l0,l1=descend(m,V,W,M,100,lr); print(tag,i,'planner %.4f exact beam %.4f best %.4f | fixed-traj %.4f->%.4f'%(np.mean(v/rv.TM),b,best,l0,l1),np.bincount(M,minlength=4),'%.0fs'%(time.time()-t),flush=True); m=m2; lg.flush()
