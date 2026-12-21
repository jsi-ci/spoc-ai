import sys; sys.path.insert(0,sys.argv[1])
import numpy as np, lta_udp
u=lta_udp.udp
T=u.t*86400/u.TU; w=u.width*86400/u.TU
with open('inst.txt','w') as f:
    f.write(f"{len(T)} {w:.17g} {u.num_dro} {u.num_lyap} {u.num_axial}\n")
    f.write(' '.join('%.17g'%v for v in T)+'\n'); f.write(' '.join(str(int(v)) for v in u.target_signal)+'\n')
    for a in u.frequencies_dro: f.write('%.17g %.17g\n'%(a,a))
    for F,n in ((u.frequencies_lyap,u.num_lyap),(u.frequencies_axial,u.num_axial)):
        for i in range(n): f.write('%.17g %.17g\n'%(F[i],F[n+i]))
