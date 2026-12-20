"""Read the network in the same precision as ESA. Time and cost scales are independent."""

from pathlib import Path

import numpy as np

DATA = Path("data/spoc2/wormholes/database.npz")
with np.load(DATA) as z:
    a, b = z["edges"].T.copy()
    m, v = (z["meanvar"].astype(np.float32).astype(np.float64) * [1000, 10000]).T.copy()
    origins = z["origins"].copy()
    delays = z["delays"].astype(np.float32).astype(float) * 1000
    dest = int(z["destination"])
    goal = delays[-1] - delays[0] - 1000
N = 10001
