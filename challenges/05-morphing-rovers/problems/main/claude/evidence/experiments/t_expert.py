import sys; sys.path.insert(0,'src'); from common import *; import plan2 as P2, time
f=sys.argv[1]; K=int(sys.argv[2]) if len(sys.argv)>2 else 4
m=np.load(f)['m']; rv.arch(ARCH); x=init_net(m); x[0:0]=0
# dummy features (expert needs none): use direct small maps
rv.features(x)
P2.setup(8,3,4); P2.edges(m,K); print('corr',P2.L.p2_corridor(1.2,12.)); P2.edges(m,K); v=P2.solve(1,1.12,15.); print('plan %.4f'%np.mean(v/rv.TM))
for h in (1,2,3,4):
    t=time.time(); r=rv.ev(x,beta=1.,xp=1,msup=1,look=h); print('look',h,'expert exact score %.4f reached %d'%(r.f,(r.T>0).sum()),'%.2fs'%(time.time()-t)); print(np.round(r.fit,2))
print(np.round(v/rv.TM,2))
for nz in (0.05,0.15): r=rv.ev(x,beta=1.,xp=1,msup=1,look=2,noise=nz); print('expert with heading noise',nz,r.f)
