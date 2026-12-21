# write filtered column file: filt.py K rcmax out
import sys,numpy as np
K,r,out=sys.argv[1],float(sys.argv[2]),sys.argv[3]
rc=np.load(f'rc_{K}.npy'); orb=np.fromfile('cols_orb.i32',np.int32);off=np.fromfile('cols_off.i32',np.int32);pos=np.fromfile('cols_pos.i16',np.int16);ph=np.fromfile('cols_ph.f64')
ids=np.flatnonzero(rc<=r); ln=np.diff(off)[ids]; 
idx=np.repeat(off[ids]-np.r_[0,np.cumsum(ln)[:-1]],ln)+np.arange(ln.sum())
with open(out,'wb') as f:
    np.array([len(ids),ln.sum()],np.int32).tofile(f); orb[ids].tofile(f); np.r_[0,np.cumsum(ln)].astype(np.int32).tofile(f); pos[idx].tofile(f); ph[ids].tofile(f); rc[ids].astype(np.float32).tofile(f)
print(len(ids))
