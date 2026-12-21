"""merge all large_*.npz tables into one memory-mapped file shared by all workers"""
from solve_large import *
f=Flat(1051)
for t in TABS: f.add(os.path.join(ROOT,'work',f'large_{t}.npz'))
f.dump(os.path.join(ROOT,'work','large_all'));print('rows',len(f.off),'GB',f.p*4/1e9)
