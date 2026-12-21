"""python merge.py <problem> <other archive.npz>: re-evaluate the other lineage's archived orders and merge them."""
import sys
import numpy as np
from archive import Archive, select
A = Archive(sys.argv[1]); z = np.load(sys.argv[2]); t = z['t']; o = z['o']; seen = set(); h0 = select(A.load()[0], A.n)[0]
for w in np.where(t < A.load()[0])[0]:
    k = o[w].tobytes()
    if k not in seen:
        seen.add(k); r = A.submit(o[w].astype(np.int64), 'merge-lineage', {'width_in_other_archive': int(w)}, target=int(w))
print(sys.argv[1], h0, '->', select(A.load()[0], A.n)[0], 'orders re-evaluated', len(seen))
