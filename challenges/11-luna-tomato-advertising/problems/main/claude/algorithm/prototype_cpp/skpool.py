# pool from LP duals with a dense skeleton fixed: skpool.py K rcmax out orbit...
import sys; K_=sys.argv[1]; rcm=float(sys.argv[2]); outf=sys.argv[3]; S_=[int(a) for a in sys.argv[4:]]
sys.argv=['skel.py',K_,'0','/dev/null']
src=open('skel.py').read(); src=src[:src.index('res=[]; t=time.time()')]; exec(src)
ob,v,d0,cd=solveS(tuple(Dorb.index(o) for o in S_)); print('LP skeleton',S_,ob)
r=red(v)+d0
for o,dd in cd.items(): r[(orb==o)&dense]+=dd
r[dense&~np.isin(orb,S_)]=-99; rc=-r; ids=np.flatnonzero(rc<=rcm); ph=np.fromfile('cols_ph.f64'); print('pool',len(ids),[(t,int((rc<=t).sum())) for t in (0.01,.5,1,1.5,2,3)])
ln=np.diff(off)[ids]; P=np.concatenate([pos[off[i]:off[i+1]] for i in ids]).astype(np.int16)
with open(outf,'wb') as f:
    np.array([len(ids),len(P),0],np.int32).tofile(f); orb[ids].tofile(f); np.r_[0,np.cumsum(ln)].astype(np.int32).tofile(f); np.zeros(len(ids)+1,np.int32).tofile(f); P.tofile(f); ph[ids].tofile(f)
