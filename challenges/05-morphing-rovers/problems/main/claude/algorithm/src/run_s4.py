import sys; sys.path.insert(0,'src'); from dagger2 import *; import tube
src,run,T,lr=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]); masks=sys.argv[5] if len(sys.argv)>5 else None
x0=np.load(src)['x'].copy()
if masks: x0[:484]=np.load(masks)['m']
rv.arch(ARCH); rv.features(x0); planner(x0[:484],c=(1.15,10.)); weights(); lg=evlog.Log(run)
Tb,tr=tube.beam(x0); pts=[tr[s,:Tb[s]+1,:2].copy() for s in range(30)]; v,res=tube.build(x0,pts,R=40.,h=3.); Tb,tr=tube.beam(x0); pts=[tr[s,:Tb[s]+1,:2].copy() for s in range(30)]; print('beam in tube %.4f'%np.mean(Tb/rv.TM),flush=True)
v,res=tube.build(x0,pts,R=36.,h=2.); print('tube %.4f; start clean %.4f expert %.4f'%(np.mean((v-1)/rv.TM),rv.ev(x0).f,rv.ev(x0,beta=1.,xp=1,msup=1,look=1).f),flush=True); np.savez('data/%s_pts.npz'%run,**{'p%d'%i:p for i,p in enumerate(pts)})
b,md,_=train2(x0.copy(),lg,T,lr=lr,tag='_'+run,every=180.,fresh=10,nrep=8,bs=10,look=1,imw=.5,qw=1.,cap=4000,end=.02,prefill=30,noises=[0,0,.02,.04,.08],guard=.6); r=rv.ev(b[1]); print('best %.4f final median %.4f'%(b[0],md),np.round(r.fit,2),flush=True)
