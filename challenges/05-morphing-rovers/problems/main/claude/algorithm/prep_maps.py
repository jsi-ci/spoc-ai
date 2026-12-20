import sys,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'official')
import numpy as np, torch, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import morphing_udp_official as m
u=m.morphing_rover_UDP()
fig,ax=plt.subplots(2,6,figsize=(30,12))
P=m.SCENARIO_POSITIONS.numpy()
with open('data/maps.bin','wb') as f:
    np.array([6],np.int32).tofile(f)
    for i,h in enumerate(u.env.heightmaps):
        a=h.numpy().astype(np.float32); np.array(a.shape,np.int32).tofile(f); a.tofile(f)
        gy,gx=np.gradient(a); g=np.hypot(gx,gy)
        lo=a-np.array(a); 
        print(i+1,a.shape,'grad pct',np.percentile(g,[10,25,50,75,90,99]).round(3))
        H=a.shape[0]
        ax[0,i].imshow(a,cmap='terrain'); ax[1,i].imshow(g,vmax=3)
        for s in P[i]:
            for k in (0,1): ax[k,i].plot([s[0],s[2]],[H-s[1],H-s[3]],'r-'); ax[k,i].plot(s[0],H-s[1],'bo')
        for s in P[i]:
            n=400; t=np.linspace(0,1,n); c=(s[0]+(s[2]-s[0])*t).astype(int); r=(H-(s[1]+(s[3]-s[1])*t)).astype(int)
            print('   d0 %.0f Tmin %.1f  grad along line pct'%(np.hypot(*(s[2:]-s[:2])),np.hypot(*(s[2:]-s[:2]))/11),np.percentile(g[r.clip(0,H-1),c],[10,50,90]).round(2))
    P.astype(np.float32).tofile(f)
plt.tight_layout(); plt.savefig('logs/maps.jpg',dpi=45)
